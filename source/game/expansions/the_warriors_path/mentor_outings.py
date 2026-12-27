from html import escape
from copy import deepcopy
from wilder_worlds_core.ground_conditions import snapshot
from wilder_worlds_core.wildlife_patrols import environment
from . import activities, training


HUNTING = (
    (
        "read the wind",
        "A breeze stirs your whiskers. You catch the scent of {quarry}.",
        "You circle downwind. The {prey} never catches your scent, and one pounce is all it takes.",
        "The breeze carries your scent straight to the {prey}. By the time you spring, it’s gone.",
        "circles until the breeze blows straight into your faces. Now you can smell the {prey} without giving yourselves away",
    ),
    (
        "choose the pounce",
        "Just ahead, {quarry} pauses in the open.",
        "You wait one more heartbeat. The {prey} edges closer. This time your paws close around it.",
        "You spring too soon. Your paws come down a whisker short of the {prey}.",
        "waits for the {prey} to move on, then shows you how far a single spring will carry you",
    ),
    (
        "move quietly",
        "You spot {quarry} just beyond a tangle of dry twigs.",
        "You pick your way over the twigs without a sound and pin the {prey} beneath your paws.",
        "Snap! A twig breaks under your hind paw. The {prey} vanishes.",
        "steps over a twig and sets each hind paw exactly where a forepaw landed. You try it once the {prey} has gone",
    ),
    (
        "follow the trail",
        "Just ahead, {quarry} slips out of sight.",
        "A flicker of movement gives the {prey} away. You drop into a crouch and catch it in one quick spring.",
        "You follow the trail until it doubles back. By the time you find the turn, the {prey} is long gone.",
        "points out a faint scrape in the dirt where the {prey} turned. You crouch beside your mentor to see it for yourself",
    ),
)

# The same four lessons seen by a patrolmate or a mentor. Keep the actions
# consistent with the pupil's account and the recollection on the way home.
HUNT_OBSERVATIONS = {
    "read the wind": (
        "The breeze shifts. {learner} freezes at the scent of {quarry}.",
        "A whisker twitches as {learner} catches the scent of {quarry} on the breeze.",
        "{learner} circles downwind. The {prey} never catches a whiff of cat until it’s between two paws.",
        "The wind carries {learner}’s scent straight to the {prey}. It vanishes before the pounce.",
    ),
    "choose the pounce": (
        "Just ahead, {quarry} pauses in the open. {learner} bunches up to spring.",
        "{learner} measures the distance to {quarry} with a long, steady stare.",
        "{learner} waits one more heartbeat. The {prey} edges closer. This time the pounce lands squarely on it.",
        "{learner} springs too soon. A whisker’s breadth more and the {prey} would have been fresh-kill.",
    ),
    "move quietly": (
        "Only a few dry twigs lie between {learner} and {quarry}. One lies right under a raised paw.",
        "{learner} stops with one paw in the air. Beyond a tangle of brittle twigs sits {quarry}.",
        "{learner} steps over the last twig without a sound and pins the {prey} in one leap.",
        "Snap! A twig breaks under {learner}’s hind paw. The {prey} is gone.",
    ),
    "follow the trail": (
        "{learner} darts forward after {quarry} and stops short. Where did it go?",
        "A glimpse of {quarry}, then nothing. {learner} sniffs along the trail.",
        "{learner} finds the turn in the trail. A flicker of movement, a quick spring, and the {prey} is caught.",
        "The trail doubles back. By the time {learner} finds the turn, the {prey} is long gone.",
    ),
}

HUNT_QUESTIONS = {
    "read the wind": (
        "Where would you stand so it won’t smell you coming?",
        "Feel that breeze? Which way should we go?",
        "Mind the wind. Which side?",
        "I’d rather the wind didn’t introduce us. Which way round?",
        "Which side, then? Don’t make me tell you.",
    ),
    "choose the pounce": (
        "Could you reach it from here?",
        "Take your time. You’ll know when it’s close enough.",
        "Wait. Is it close enough yet?",
        "Think your legs have grown since yesterday? How far can you spring?",
        "Try judging the distance before you leap for once.",
    ),
    "move quietly": (
        "Can you get past those twigs without snapping one?",
        "Quiet paws. I’ll wait here so I don’t give you away.",
        "Watch your hind paws. Go on.",
        "I’ll shut my eyes. Let’s see if I can hear you coming.",
        "One loud pawstep and you’ll scare it off. Go on, then.",
    ),
    "follow the trail": (
        "Which way did it go?",
        "Did you see where it went? I’ll follow you.",
        "Find the trail. You lead.",
        "Well, it didn’t vanish into thin air. Where would you hide?",
        "You were watching, weren’t you? Which way did it go?",
    ),
}


SHOREBIRDS = {
    "small gull": "tugs at a strand of kelp, bracing both feet against it",
    "tern": "runs its beak through the long feathers of one wing",
    "sandpiper": "hurries after a retreating wave, stabbing at the sand",
    "dunlin": "probes the wet sand with its curved bill",
    "plover": "runs a few steps, stops, then stamps one foot against the sand",
}


def _shorebird_stalk(ctx, season, bird, cautious):
    from dialogue.voices import disposition, temperament

    mentor, pupil = ctx["mentor"], ctx["learner"]
    role = ctx["role"]
    habitat = ctx["habitat"]
    beach = habitat.get("site") and habitat.get("water") in ("sea", "ocean")
    winter = str(season).casefold() == "leaf-bare"
    if beach:
        lead = "A cold wave rattles the shells" if winter else "The surf dies to a hiss"
        sight = f"{lead}. A {bird} {SHOREBIRDS[bird]}."
        cue = "Step when the waves break. Can you hear your own paws?"
        joke = "Think you can be quieter than the sea? I’ll give you a head start."
        step, sound = "the next wave", "Two shells grind together"
        lesson = "takes a step with each crash of the waves, then waits for the next one"
        move = "Move with the surf"
        practice = "time pawsteps with the surf"
    else:
        lead = "fluffs out its feathers against the cold" if winter else "shakes out its wings"
        sight = f"A {bird} {lead} and tucks its beak under one wing. One bright eye still shows."
        cue = "Watch that eye. Wait until the feathers cover it."
        joke = "It’s got one eye on you. I’ve got two."
        step, sound = "the bird to turn away", "A feather drifts aside"
        lesson = "takes a step each time the bird buries its beak in its feathers"
        move = "Wait for the eye to disappear"
        practice = "approach a preening bird"
    bond = disposition(mentor, pupil)
    if bond == "hostile":
        cue = "Let’s see if you can get close without warning it for once."
    elif bond == "guarded":
        cue = "Quiet paws. Show me."
    elif temperament(mentor) == "wry":
        cue = joke

    if role == "learner":
        intro = f"{sight} {mentor.name} whispers, “{cue}”"
        hit = f"You wait for {step}, creep a tail-length closer and catch the {bird} before it can spread its wings."
        miss = f"{sound}. The {bird} spots you and takes off. You feel the wind of its wings on your nose."
        demo = f"“Show me?” You watch as {mentor.name} {lesson}. The {bird} flies off."
    else:
        if role == "mentor":
            intro = f"{sight} You whisper to {pupil.name}, “{cue}”"
            demo = f"You demonstrate the stalk for {pupil.name}, stopping well short of the {bird}."
            move = "Let your pupil try"
        else:
            reaction = "holds one paw still in the air" if cautious else "inches closer, belly low"
            intro = f"{sight} {pupil.name} {reaction}. {mentor.name} whispers, “{cue}”"
            demo = f"{mentor.name} {lesson}. {pupil.name} copies the movement as the {bird} flies off."
            move = "Practise together"
        hit = f"{pupil.name} waits for {step}. A silent step, one leap, and the {bird} is caught."
        miss = f"{sound}. The {bird} sweeps past {pupil.name} in a rush of wings."
    return intro, hit, miss, demo, move, practice


PECKING_BIRDS = {
    "blackbird", "chukar", "dove", "grouse", "lark", "mountain quail", "quail",
    "robin", "sparrow", "starling", "thrush", "wood pigeon", "young pigeon",
}


def hunting_cue(mentor, learner, label, *, animal=None):
    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(mentor, learner)
    manner = temperament(mentor)
    if bond == "hostile":
        tone = 4
    elif bond == "guarded":
        tone = 2
    elif label == "move quietly" and upbringing(mentor) == "kittypet":
        return "Those twigs are worse than a bell on a collar. Can you sneak past?"
    elif label == "move quietly" and animal in PECKING_BIRDS:
        return ("Every time that beak comes up, you’re a stump. Think you can be a stump?"
                if manner == "wry" else "Move while it’s pecking. Freeze when it looks up.")
    elif manner == "wry":
        tone = 3
    elif bond in ("friendly", "close", "devoted"):
        tone = 1
    else:
        tone = 2 if manner == "blunt" else 0
    return HUNT_QUESTIONS[label][tone]


def departure(ctx, row, owner, player):
    from wilder_worlds_core.litter_news import joined_names

    purpose = {
        "hunting": "to hunt",
        "med": "to gather herbs",
        "border": "on a border patrol",
        "training": {
            "Sparring": "to spar",
            "Ambush": "to practise ambushes",
            "Footwork": "to practise your footwork",
            "Brawling": "to practise fighting at close quarters",
            "Climbing": "to practise climbing",
        }.get(row["focus"], "to train"),
    }[row["kind"]]
    site = "the training hollow" if ctx["site"].lower() == "training hollow" else ctx["site"]
    names = [str(owner.all_cats[i].name) for i in dict.fromkeys(row["participants"])
             if i != player.ID]
    site = ctx["site"]
    direction, border, neighbor = site.partition(" border - ")
    if border and direction and neighbor:
        edge = f"the {direction.lower()} border"
        if neighbor in ("inner passage", "outer territory"):
            site = f"{edge} by the {neighbor}"
        else:
            site = f"{edge} with {neighbor}"
        if row["kind"] == "border":
            if player.ID in row["participants"]:
                names.insert(0, "You")
            return f"{joined_names(names)} patrol {site}."
    elif site in ("Well", "Bat cave", "Huge boulder"):
        site = "the " + site.lower()
    if player.ID in row["participants"]:
        if row["kind"] == "training" and ctx["role"] == "learner" and len(names) == 1:
            return f"You head to {site} {purpose}."
        company = " with " + joined_names(names) if names else ""
        return f"You head to {site} {purpose}{company}."
    return f"{joined_names(names)} head to {site} {purpose.replace('your footwork', 'their footwork')}."


BORDER = (
    (
        "read the markers",
        "asks you to find where the Clan’s scent marks need renewing",
        "identify the faded marks and renew them with the group",
        "miss a faded marker; your mentor points it out before the group moves on",
        "walks the boundary with the group, showing how fresh and old markers differ",
    ),
    (
        "recognize the boundary",
        "asks you to trace the boundary without crossing it",
        "keep to your Clan’s side and explain the landmarks correctly",
        "hesitate at a turn; your mentor stops the group and corrects your route",
        "takes the lead and explains the boundary’s turns while the group follows",
    ),
    (
        "report clearly",
        "asks what you would report about the route you have just walked",
        "give a clear account of where the group went and what you actually observed",
        "leave out part of the route; your mentor helps you put the account in order",
        "demonstrates a concise report, separating observations from guesses",
    ),
)
DRILLS = {
    "Sparring": (
        (
            "block a strike",
            "Can you stop my paw before I touch your ear?",
            "You catch the blow on your foreleg. “I saw your shoulder move,” you explain.",
            "A soft paw brushes your ear before you can block it. This time {mentor} moves slowly enough for you to follow.",
            "slows the movement down so the group can practise the block step by step",
        ),
        (
            "time a counter",
            "When do you think you could get a blow in?",
            "You wait until {mentor} shifts weight onto one paw, then tap the other. “Now.”",
            "You dart in too soon. {mentor} neatly catches your paw and shows you where you left yourself open.",
            "demonstrates the opening with sheathed paws before the group repeats it",
        ),
    ),
    "Footwork": (
        (
            "keep your balance",
            "Follow my tail. I might turn.",
            "You swing round on your hind paws and come nose to nose with {mentor}.",
            "You turn so fast you trip over your own paws. {mentor} traces a wider curve in the dirt for you to follow.",
            "walks through the turn slowly, showing where each paw belongs",
        ),
        (
            "recover your stance",
            "One step sideways. Now hold still.",
            "You settle with all four paws under you. Even a nudge from {mentor} can’t tip you over.",
            "You have to take a second step to keep from toppling. “Try a shorter stride.”",
            "shows the group how to recover balance before trying to move again",
        ),
    ),
    "Ambush": (
        (
            "choose your cover",
            "I’ll close my eyes till you’re hidden. Ready?",
            "You slip behind a clump of grass. By the time {mentor} turns, you’re close enough to tap the tip of a tail.",
            "You duck behind a bush. One branch springs back, scattering leaves over your ears. “Found you.”",
            "shows the group how the cover reveals a careless approach",
        ),
        (
            "watch your shadow",
            "Try to get right up to me this time.",
            "You keep to the shade until you’re close enough to whisper, “Boo.” Both ears shoot up.",
            "“I can see you.” You look down. Your shadow has crept ahead of you.",
            "takes the group through the approach, pointing out exposed positions",
        ),
    ),
    "Brawling": (
        (
            "break a hold",
            "Suppose I’ve pinned you. How do you get free?",
            "You go limp for a heartbeat, twist and slip out of the hold.",
            "The harder you shove, the tighter the hold feels. {mentor} lets go. “Try rolling towards me.”",
            "demonstrates how to change leverage without using unsheathed claws",
        ),
        (
            "stay on your paws",
            "Watch which way I lean.",
            "You let the feint pass and stay on your paws. {mentor} has to turn to find you.",
            "You lean into a shove that never comes. {mentor} steadies you before you fall.",
            "demonstrates the feint slowly so the group can practise its footing",
        ),
    ),
}
DRILL_CHOICES = {
    "Sparring": (
        (
            "Block the strike",
            "Watch the block first",
            "Offer a sheathed strike",
            "Demonstrate the block",
            "Watch my shoulder, then bring your paw across. Keep your claws in.",
            "{learner} meets your sheathed paw with a clean block. You let the exchange end and ask what gave the movement away.",
            "{learner} blocks too late. You stop the strike short, reset the stance and repeat it slowly together.",
            "You ask {learner} to offer a slow, sheathed strike, then show where a block meets it. The group repeats both roles.",
        ),
        (
            "Wait for the counter",
            "Watch the opening first",
            "Leave a safe opening",
            "Show a controlled counter",
            "Do not chase my first paw. Wait until I have to settle my weight.",
            "{learner} waits for your weight to shift and taps a controlled counter. You discuss the opening before changing roles.",
            "{learner} rushes into the first movement. You pause, point out the exposed stance and let the group try the sequence again.",
            "You move through a strike and counter at walking pace, showing {learner} where the opening appears. Everyone repeats it with sheathed paws.",
        ),
    ),
    "Footwork": (
        (
            "Turn in a low stance",
            "Watch the turn first",
            "Set a turning exercise",
            "Walk through the turn",
            "Stay low through the turn. Put each paw down before you move the next.",
            "{learner} turns without crossing paws. You change direction once more and let the group compare the two stances.",
            "{learner} crosses paws on the turn. You slow the exercise and work through the foot placement together.",
            "You walk the turn for {learner}, pausing at each paw placement. The group follows the same pattern before adding speed.",
        ),
        (
            "Sidestep and settle",
            "Watch the recovery first",
            "Ask for a sidestep",
            "Show how to reset",
            "Take one step aside, then find your balance before moving again.",
            "{learner} settles into a balanced stance after the sidestep. You add a small feint and let the group practise recovering again.",
            "{learner} leans too far and needs another step. You stop the feint and help find a steadier stance.",
            "You exaggerate a small lean, then show {learner} how to settle before the next movement. The group practises the recovery slowly.",
        ),
    ),
    "Ambush": (
        (
            "Approach through cover",
            "Inspect the cover first",
            "Choose a practice target",
            "Show the concealed route",
            "Choose what will hide you before you move. This is practice; stop your pounce short.",
            "{learner} stays hidden until the controlled practice pounce. You retrace the approach together and point out the cover that worked.",
            "The cover moves before {learner} reaches the target. You call a halt and compare a quieter approach together.",
            "You walk the edge of the cover with {learner}, showing where a moving pelt becomes visible. The group repeats a careful approach.",
        ),
        (
            "Keep your movement hidden",
            "Watch the exposed ground",
            "Watch the pupil approach",
            "Show the exposed positions",
            "Keep your movement below the cover. A flick of your tail can reveal you before you pounce.",
            "{learner} reaches the practice target without letting movement show above the cover. You compare the route with the more exposed ground nearby.",
            "{learner} moves above the edge of the cover. You stop the approach and show how a lower stance keeps the movement concealed.",
            "You show {learner} how a raised tail reveals a position, then take the group through a lower, sheltered approach.",
        ),
    ),
    "Brawling": (
        (
            "Shift out of the hold",
            "Watch the leverage first",
            "Offer a gentle hold",
            "Show the safe release",
            "Do not force against the hold. Shift your weight; I will let go as soon as you need me to.",
            "{learner} shifts weight and slips safely out of your gentle hold. You compare the movement from both sides before repeating it.",
            "{learner} pushes into the hold. You release immediately, explain the direction of the weight shift and practise it without pressure.",
            "You show {learner} the weight shift without tightening a hold. The group repeats the release slowly, keeping claws sheathed.",
        ),
        (
            "Balance through the feint",
            "Watch the shoulder feint",
            "Offer a shoulder feint",
            "Show the balancing step",
            "Watch my shoulder, but keep your weight over your own paws. We will keep this slow.",
            "{learner} adjusts the stance and stays upright through your controlled feint. You let the group practise the balancing step in turn.",
            "{learner} loses the stance. You stop before a tumble and work through the balancing step together.",
            "You make a slow shoulder feint, pausing to show {learner} how the supporting paws keep their balance. The group repeats the movement without impact.",
        ),
    ),
}
DRILLS["Climbing"] = (
    (
        "test a paw hold",
        "How can you tell if that bark will hold you?",
        "A flake comes away under your claws. You find a firmer patch and pull yourself onto the low fork.",
        "You reach up too soon and the bark peels away. Back on the ground, {mentor} shows you how to test it.",
        "shows how to test a hold on the low trunk, while you practise paw placement at its base",
    ),
    (
        "choose a short landing",
        "Show me where you’ll land before you jump.",
        "You pick a broad spot on the next fork. Your paws land just where you meant them to.",
        "You start to spring, then hesitate. {mentor} points out a nearer fork and waits for you to choose a landing.",
        "demonstrates a short step between the low forks while you watch from the ground",
    ),
)
DRILL_CHOICES["Climbing"] = (
    (
        "Test the bark before moving",
        "Watch from the ground",
        "Let your pupil test a hold",
        "Show secure paw placement",
        "Try the bark with your paws before you move. We will stay low, and you can stop whenever you need to.",
        "{learner} checks the hold, then settles securely on the low fork. You let the group take turns while you watch each attempt.",
        "{learner} reaches before settling their paws. You stop the attempt at the base of the tree and practise finding a hold together.",
        "You show the paw placements on the low trunk. {learner} stays at the base and practises the movements without climbing.",
    ),
    (
        "Choose the broad nearby landing",
        "Watch the low step first",
        "Let your pupil choose the landing",
        "Demonstrate the low step",
        "Choose a landing within an easy step, then wait until the other cat is clear. There is no need to go higher today.",
        "{learner} chooses the broad nearby fork and makes a short, balanced step. You keep the other cats on the ground until the landing is clear.",
        "{learner} starts to shift their weight before choosing a landing. You stop the movement and reset without anyone falling.",
        "You demonstrate the short step and show where each paw lands. {learner} watches from the ground and practises the balance at the base.",
    ),
)
HERBS = (
    (
        "observe before picking",
        "asks you to describe the plants along this part of the route",
        "compare the plants carefully and explain which details need checking before anything is picked",
        "confuse two shapes; your mentor stops you and explains the difference before anything is picked",
        "shows the group how to compare leaves and stems without uprooting a plant",
    ),
    (
        "plan a careful harvest",
        "asks how you would gather supplies without stripping a patch bare",
        "explain how to leave roots and young growth undisturbed",
        "overlook the young growth; your mentor explains why the patch needs time to recover",
        "demonstrates how to inspect a patch and decide what must be left growing",
    ),
    (
        "check a supply bundle",
        "asks you to check the group’s carrying leaves before gathering anything",
        "sort the sound leaves from the damaged ones and prepare a secure bundle",
        "choose a torn leaf; your mentor shows where the bundle would come apart",
        "demonstrates how to fold a secure carrying bundle while the group practises",
    ),
)

PUBLIC_EXERCISES = {
    "report clearly": "trace the patrol’s route in the dirt",
    "keep your balance": "keep a balanced stance",
    "recover your stance": "recover a stable stance",
    "choose your cover": "choose suitable cover",
    "watch your shadow": "keep their shadow from giving them away",
    "stay on your paws": "stay upright through a feint",
}


def learners(row, owner):
    return [
        owner.all_cats[i]
        for i in row["participants"]
        if i in row["mentors"]
        and row["mentors"][i] in row["participants"]
        and activities.apprentice(owner.all_cats[i])
    ]


def context(patrol, row, owner, game, biome, camp):
    students = learners(row, owner)
    if not students:
        return None

    player = game.clan.your_cat
    learner = (
        player
        if player in students
        else next(
            (cat for cat in students if row["mentors"][cat.ID] == player.ID),
            students[0],
        )
    )
    mentor = owner.all_cats[row["mentors"][learner.ID]]
    site = row.get("destination", {}).get("name") or (
        "the training hollow" if row["kind"] == "training" else "the Clan’s territory"
    )
    ground = snapshot(game, row["group"], learner)
    weather = (
        "The damp ground gives a little beneath each paw."
        if ground["wet"]
        else "Snow packs between your toes."
        if ground["snow"]
        else "The ground is hard with frost."
        if ground["frozen"]
        else ""
    )
    role = (
        "learner"
        if game.clan.your_cat is learner
        else "mentor"
        if game.clan.your_cat is mentor
        else "observer"
    )
    return dict(
        mentor=mentor,
        learner=learner,
        students=students,
        site=site,
        weather=weather,
        role=role,
        habitat=environment(patrol, game, biome, camp),
    )


def lesson_signal(mentor, pupil):
    known = set()
    for cat in (mentor, pupil):
        for name, details in (getattr(cat, "permanent_condition", None) or {}).items():
            if isinstance(details, dict) and details.get("born_with") and details.get("moons_until") not in (None, -2):
                continue
            known.add(name)
    if known.intersection(("blind", "failing eyesight")):
        return "touch"
    if known.intersection(("deaf", "partial hearing loss")):
        if known.intersection(("lost their tail", "born without a tail")) or any(
            "NOTAIL" in getattr(getattr(cat, "pelt", None), "scars", ()) for cat in (mentor, pupil)
        ):
            return "touch"
        return "tail"
    return None


PRACTICE_STEPS = {
    "read the markers": ("find the faintest scent mark", "pick out the one that’s almost gone", "miss a faint trace beneath the roots"),
    "recognize the boundary": ("follow the scent line around the bend", "find the sharp bend without crossing the line", "lose the trail where it doubles back"),
    "report clearly": ("trace the patrol route in the earth", "mark every turn with a paw", "skip a bend and have to start again"),
    "observe before picking": ("compare the stems by touch", "find the fine hairs on one stem", "miss the fine hairs until the stem brushes your nose"),
    "plan a careful harvest": ("find a thick patch and leave the new shoots alone", "find a good patch with plenty of room for new growth", "nearly tread on the tender shoots"),
    "check a supply bundle": ("fold a leaf into a bundle", "tuck the ends in snugly", "let one end come loose"),
    "block a strike": ("turn a blow aside", "turn the paw aside just before it brushes your muzzle", "lift your paw too late and get a soft tap on the nose"),
    "time a counter": ("strike back as the paw drops", "catch the other paw on its way down", "spring too soon and miss the opening"),
    "keep your balance": ("turn low to the ground", "pivot neatly on one hind paw", "tangle your front paws on the turn"),
    "recover your stance": ("sidestep and stop", "stop with all four paws firmly planted", "need an extra step to steady yourself"),
    "choose your cover": ("creep along the sheltered side of a log", "reach the end without stirring a leaf", "brush a tuft of dry grass and give yourself away"),
    "watch your shadow": ("keep low beneath the brambles", "slip under the last branch without disturbing it", "snag a thorn and set the whole bush shaking"),
    "break a hold": ("slip out of a hold", "twist sideways and wriggle free", "push straight up and stay pinned until the grip loosens"),
    "stay on your paws": ("brace against a shoulder shove", "lean into the nudge and hold your ground", "stagger sideways at the first nudge"),
    "test a paw hold": ("test the bark at the foot of the tree", "hook your claws into a firm ridge of bark", "pull a loose strip of bark off the trunk"),
    "choose a short landing": ("feel out a step between two low roots", "step across and settle on the wider root", "draw your paw back as it slides on the narrow root"),
}


def signal_scene(signal, role, mentor, learner, task):
    from dialogue.voices import disposition

    close = all(disposition(a, b) in ("devoted", "close")
                for a, b in ((mentor, learner), (learner, mentor)))
    if role == "learner":
        if signal == "tail":
            cue = f"{mentor.name} waits until you’re facing each other. A flick of the tail gives you the signal."
        else:
            cue = f"{mentor.name} taps your shoulder twice. Your turn."
        if close:
            cue += " The tip curls back into a little hook. You return the gesture." if signal == "tail" else " For a moment you lean into the familiar warmth."
        return cue + f" Time to {task}."
    if role == "mentor":
        if signal == "tail":
            cue = f"You wait until {learner.name} looks your way. One flick of your tail will be the signal."
        else:
            cue = f"You brush {learner.name} on the shoulder. Two taps will mean it’s time to start."
        return f"{cue} It’s time for {learner.name} to {task}."
    cue = "turn to face each other and trade tail signals" if signal == "tail" else "stand shoulder to shoulder for a moment"
    return f"{mentor.name} and {learner.name} {cue}. It’s time to {task}."


def adapted_drill(signal, role, mentor, pupil, label):
    task, success, retry = PRACTICE_STEPS[label]
    opening = signal_scene(signal, role, mentor, pupil, task)
    if role == "learner":
        lesson = (f"You fall in beside {mentor.name} and feel each shift of weight against your shoulder."
                  if signal == "touch" else f"{mentor.name} faces you and goes through each movement slowly. You mirror it.")
        return opening, f"You {success}.", f"You {retry}.", lesson, task.capitalize(), "Try it side by side"
    if role == "mentor":
        return (opening, f"{pupil.name} gets it right and nudges you for another turn.",
                f"{pupil.name} hesitates midway. You start again, a little slower.",
                f"You let {pupil.name} lean against your shoulder and go through the first movement together.",
                "Give the signal", "Guide the first move")
    return (opening, f"{pupil.name} finishes on the first try.", f"{pupil.name} stops halfway and starts again.",
            f"{mentor.name} and {pupil.name} try the first movement side by side.", "Join in", "Let them go first")


def completed_drill(mentor, pupil, focus, exercise, succeeded):
    from dialogue.voices import disposition, temperament

    label = DRILLS[focus][exercise][0]
    task, success, retry = PRACTICE_STEPS[label]
    result = (success if succeeded else retry).replace("yourself", "themself").replace("your ", "their ")
    signal = lesson_signal(mentor, pupil)
    if signal:
        opening = signal_scene(signal, "observer", mentor, pupil, task)
        feedback = (f"{mentor.name} gives the next signal." if succeeded else
                    f"{mentor.name} goes over the movement again beside {pupil.name}.")
    else:
        opening = f"{mentor.name} asks {pupil.name} to {task}."
        bond, tone = disposition(mentor, pupil), temperament(mentor)
        if bond in ("hostile", "guarded") or tone == "blunt":
            words = "Better. Keep that up." if succeeded else "Slow down. Watch my paws."
        elif bond in ("close", "devoted"):
            words = "That's it! I knew you could do it." if succeeded else "Easy. We'll go through it together."
        elif tone == "wry":
            words = "Look at you getting the hang of it!" if succeeded else "Even I had to learn that one. Let's try slowly."
        else:
            words = "Good. Remember that movement." if succeeded else "Watch once more, then we'll try again."
        feedback = f"{mentor.name} says, “{words}”"
    return f"{opening} {pupil.name} tries it. They {result}. {feedback}"


def _hunt_lessons(learner, owner, game, now):
    from dialogue.nursery_games import hunting_lessons

    if not getattr(getattr(game.clan, "_ww_journal", None), "extra", {}).get("ww_kit_play"):
        return {}
    from integration.core_features import kit_play

    try:
        return hunting_lessons(learner, owner, kit_play.data(game), kit_play.home(game), now)
    except (ValueError, TypeError, KeyError):
        # Leave an unreadable optional archive intact and run the ordinary lesson.
        return {}


def records(patrol, row, owner, game, season, biome, camp):
    from .climbing import problem

    if blocked := problem(row, owner, game):
        raise activities.ActivityError(blocked)
    ctx = context(patrol, row, owner, game, biome, camp)
    if ctx is None:
        return None
    kind = row["kind"]
    scenes = (
        HUNTING
        if kind == "hunting"
        else BORDER
        if kind == "border"
        else HERBS
        if kind == "med"
        else DRILLS.get(row["focus"], ())
    )
    field = None
    animals = [None]
    if kind == "hunting":
        from wilder_worlds_core import field_conditions

        habitat = ctx["habitat"] or {}
        if habitat.get("site"):
            field = field_conditions.wildlife(habitat["site"], habitat, str(season))
        pool = field["land"] if field else habitat.get("prey", ())
        animals = [animal for animal in pool if animal != "marmot"]
    if kind == "hunting" and not animals:
        raise activities.ActivityError(
            "There is no documented prey for this assigned hunting ground."
        )
    if not scenes:
        raise activities.ActivityError("This assigned lesson has no matching exercise.")
    result = []
    mentor, learner = ctx["mentor"], ctx["learner"]
    if kind == "med":
        from wilder_worlds_core.services import rank

        if rank(mentor) != "medicine cat":
            raise activities.ActivityError(
                "This herb lesson needs its qualified medicine-cat supervisor."
            )
    if kind == "hunting":
        from dialogue.voices import temperament

        cautious = temperament(learner) == "quiet"
    journey = departure(ctx, row, owner, game.clan.your_cat)
    signal = lesson_signal(mentor, learner)
    edge = learner.relationships.get(mentor.ID)
    feeling = (
        "You’re glad you can ask for help if you need it."
        if getattr(edge, "trust", 0) >= 25
        else "You bite back a question. What if your mentor snaps at you?"
        if getattr(edge, "trust", 0) < 0
        else ""
    )
    path = skill_path(row, game)
    from .lesson_outcomes import childhood_practice, prepare

    ground = snapshot(game, row["group"], learner)
    preparation = {
        cat.ID: prepare(cat, owner.all_cats[row["mentors"][cat.ID]], path, ground, field=field)
        for cat in ctx["students"]
    }
    from .practice_requests import planned, exercise

    promise = planned(learner, mentor, row, game)
    memories = (_hunt_lessons(learner, owner, game, row["tick"])
                if kind == "hunting" and ctx["role"] == "learner" else {})
    for animal in animals:
        for n, (label, opening, success, failure, demonstration) in enumerate(scenes):
            if promise and n != exercise(promise):
                continue
            article = "an" if animal and animal[0].lower() in "aeiou" else "a"
            values = dict(prey=animal, mentor=str(mentor.name), quarry=f"{article} {animal}")
            opening = opening.format(**values)
            success = success.format(**values)
            failure = failure.format(**values)
            demonstration = demonstration.format(**values)
            role = ctx["role"]
            if role == "learner":
                intro = f"{mentor.name} {opening}."
                good = f"You {success}."
                bad = f"You {failure}."
                decline = f"“Will you show me first?” {mentor.name} {demonstration}."
                proceed = "Try the lesson"
                avoid = "Ask for a demonstration"
            elif role == "mentor":
                intro = f"You show {learner.name} how to {PUBLIC_EXERCISES.get(label, label)}."
                good = f"{learner.name} gets it right on the first try. “Show me once more,” you purr."
                bad = f"You stop {learner.name} halfway through. “Here, watch me. Then we’ll try it together.”"
                decline = f"You go first, slowing down so {learner.name} can follow along."
                proceed = "Let your pupil try"
                avoid = "Demonstrate it first"
            else:
                intro = f"{mentor.name} shows {learner.name} how to {PUBLIC_EXERCISES.get(label, label)}."
                good = f"{learner.name} gets it right. {mentor.name} gives an approving nod."
                bad = f"“Once more, a little slower,” {mentor.name} tells {learner.name}."
                decline = f"{mentor.name} shows the others how it’s done."
                proceed = "Practise together"
                avoid = "Watch the demonstration"
            reported_exercise = PUBLIC_EXERCISES.get(label, label)
            shorebird = kind == "hunting" and label == "move quietly" and animal in SHOREBIRDS
            if shorebird:
                intro, good, bad, decline, proceed, reported_exercise = _shorebird_stalk(ctx, season, animal, cautious)
            elif kind == "hunting":
                cue = hunting_cue(mentor, learner, label, animal=animal)
                bird = label == "move quietly" and animal in PECKING_BIRDS
                if bird:
                    opening = f"Beyond a scatter of dry twigs, {values['quarry']} pecks at the ground."
                    failure = f"A twig snaps under your paw. The {animal} escapes in a flurry of wings."
                if role == "learner":
                    intro = f"{opening} {mentor.name} whispers, “{cue}”"
                    good, bad = success, failure
                    proceed = ("Circle downwind", "Wait for the pounce", "Step over the twigs", "Follow the trail")[n]
                else:
                    active, watchful, catch, miss = HUNT_OBSERVATIONS[label]
                    good = catch.format(learner=learner.name, prey=animal)
                    bad = miss.format(learner=learner.name, prey=animal)
                    if bird:
                        bad = f"A twig snaps under {learner.name}’s paw. The {animal} escapes in a flurry of wings."
                    if role == "mentor":
                        intro = f"{opening} You whisper to {learner.name}, “{cue}”"
                        decline = f"You show {learner.name} how to {label} and let the {animal} go."
                    else:
                        if bird:
                            pause = "counts the pecks" if cautious else "edges closer"
                            sight = f"{opening} {learner.name} {pause}."
                        else:
                            sight = (watchful if cautious else active).format(learner=learner.name, **values)
                        intro = f"{sight} {mentor.name} whispers, “{cue}”"
                        decline = f"{mentor.name} shows {learner.name} how to {label}. The {animal} slips away."
            if kind == "training":
                (
                    try_pupil,
                    show_pupil,
                    try_mentor,
                    show_mentor,
                    spoken,
                    done,
                    corrected,
                    shown,
                ) = DRILL_CHOICES[row["focus"]][n]
                if ctx["role"] == "mentor":
                    intro = f"You turn to {learner.name}. “{spoken}”"
                    good, bad, decline = (
                        text.format(learner=str(learner.name))
                        for text in (done, corrected, shown)
                    )
                    proceed, avoid = try_mentor, show_mentor
                elif ctx["role"] == "learner":
                    intro = f"{mentor.name} {_cue(mentor)}. “{opening}”"
                    good, bad = success, failure
                    proceed, avoid = try_pupil, show_pupil
                    if row["focus"] == "Climbing":
                        decline = f"“Can I watch first?” You stay on the ground while {mentor.name} {demonstration}."
                else:
                    proceed, avoid = "Practise: " + try_pupil.lower(), show_pupil

            reported_exercise = PUBLIC_EXERCISES.get(label, label)
            if signal and kind in ("training", "med", "border"):
                intro, good, bad, decline, proceed, avoid = adapted_drill(signal, role, mentor, learner, label)
                reported_exercise = PRACTICE_STEPS[label][0]
            elif signal and kind == "hunting":
                intro = f"You pick up the scent of {values['quarry']}. " + signal_scene(
                    signal, role, mentor, learner, reported_exercise
                )
                if role == "mentor":
                    proceed, avoid = "Give the signal", "Trace the trail together"
                if role == "learner":
                    good = f"You follow the scent to the last clump of grass. One spring, and the {animal} is yours."
                    bad = f"The scent thins. You double back, but the {animal} has gone."
                    decline = f"You let the {animal} go. Side by side, you and {mentor.name} trace its path by scent."
                    avoid = "Follow the scent together"
                else:
                    guide = "you" if role == "mentor" else str(mentor.name)
                    decline = f"The {animal} slips away while {learner.name} and {guide} follow its trail together."

            parts = []
            if row.get("mentor_cover"):
                from .mentor_cover import describe

                parts.append(describe(row))
            parts.extend((journey, ctx["weather"]))
            if promise:
                skill = label if role == "learner" and not signal else reported_exercise
                parts.append(f"As promised, it’s time to practise how to {skill}.")
            parts.append(intro)
            if role == "learner" and not signal:
                parts.append(feeling)
            intro = " ".join(part.strip() for part in parts if part.strip())
            supplies = {}
            if kind == "hunting":
                supplies = {"prey": [field_conditions.size(animal, field) if field else "small"]}
            elif kind == "med":
                harvest = (" You check the plants before the others start picking." if role == "mentor"
                           else f" {mentor.name} checks the patch before anyone starts picking.")
                good += harvest
                bad += harvest
                supplies = {"herbs": ["random_herbs"]}
                avoid = "Practise without picking" if signal else "Study the plants without harvesting"
                decline += " You leave the plants to grow."

            account_intro = (
                f"{learner.name} practised how to {reported_exercise} at {ctx['site']}, "
                f"with {mentor.name} supervising. "
            )
            account_good = (
                f"{learner.name} caught the {animal}; {mentor.name} reviewed the attempt."
                if kind == "hunting"
                else f"{learner.name} completed the exercise, and {mentor.name} reviewed the attempt."
            )
            account_bad = f"{learner.name} needed a correction. {mentor.name} explained it before the group practised again."
            account_decline = f"{mentor.name} demonstrated how to {reported_exercise} for {learner.name}. The group practised together."
            if kind == "hunting":
                account_decline += f" They did not attempt to catch the {animal}."
            if kind == "med":
                account_harvest = f" {mentor.name} checked the plants before the group gathered any herbs that could safely be taken."
                account_good += account_harvest
                account_bad += account_harvest
                account_decline += " They left the plants to grow."
            from wilder_worlds_core.patrol_accounts import define

            accounts = [
                define(
                    raw,
                    account_intro + account,
                    row["participants"],
                    [learner.ID, mentor.ID],
                )
                for raw, account in (
                    (good, account_good),
                    (bad, account_bad),
                    (decline, account_decline),
                )
            ]
            ready = preparation
            memory = memories.get(label)
            if memory:
                ready = {**preparation, learner.ID: childhood_practice(preparation[learner.ID])}
                if not shorebird:
                    proceed = memory["move"]
            event = dict(
                patrol_id="ww_mentor_"
                + kind
                + "_"
                + str(n)
                + "_"
                + str(animal or row["focus"]).lower().replace(" ", "_"),
                biome=[str(biome).lower()],
                camp=["any"],
                season=[str(season).lower()],
                types=[kind],
                tags=[],
                frequency=4,
                patrol_art="hunt_general_intro",
                min_cats=len(row["participants"]),
                max_cats=len(row["participants"]),
                min_max_status={},
                intro_text=intro,
                decline_text=decline,
                chance_of_success=ready[learner.ID]["threshold"],
                success_outcomes=[
                    dict(
                        text=good,
                        exp=0,
                        frequency=4,
                        **supplies,
                    )
                ],
                fail_outcomes=[dict(text=bad, exp=0, frequency=4, **supplies)],
            )
            if memory:
                event["hunt_memory"] = dict(memory, quarry=values["quarry"])
            event["lesson_preparations"] = ready
            event["lesson_learner"] = learner.ID
            event["lesson_exercise"] = n
            event["public_accounts"] = {
                account["source_contract"]: account for account in accounts
            }
            result.append((event, proceed, avoid))
    return result


def skill_path(row, game):
    from scripts.cat.skills import SkillPath

    return (
        dict(game._wilder_worlds_runtime.get("the-warriors-path.training-drills")())[
            row["focus"]
        ]
        if row["kind"] == "training"
        else SkillPath.HUNTER
        if row["kind"] == "hunting"
        else SkillPath.HEALER
        if row["kind"] == "med"
        else SkillPath.TRACKER
    )


def events(patrol, row, owner, game, season, biome, camp):
    authored = records(patrol, row, owner, game, season, biome, camp)
    if authored is None:
        return None
    from integration.core_features.patrol_choices import contract

    generated = patrol.generate_patrol_events([record for record, _, _ in authored])
    # Eligibility filters can remove prey or reorder lessons during generation.
    lessons = {row[0]["patrol_id"]: row for row in authored}
    for event in generated:
        record, proceed, avoid = lessons[event.patrol_id]
        event._ww_mentor_lesson = True
        event._ww_lesson_preparations = record["lesson_preparations"]
        event._ww_lesson_learner = record["lesson_learner"]
        event._ww_lesson_exercise = record["lesson_exercise"]
        event._ww_hunt_memory = record.get("hunt_memory")
        event._ww_public_accounts = deepcopy(record["public_accounts"])
        event._ww_approach_definition = dict(
            contract=contract(event),
            choices=[
                dict(
                    key="try",
                    approach="task",
                    label=proceed,
                    description="",
                    route="proceed",
                    risk_label="Practice",
                ),
                dict(
                    key="demonstrate",
                    approach="help",
                    label=avoid,
                    description="",
                    route="not_proceed",
                    risk_label="Demonstration",
                ),
            ],
        )
    return generated, []


def _cue(mentor):
    from dialogue.voices import temperament

    return {"quiet": "murmurs", "blunt": "gets straight to the point",
            "wry": "twitches a whisker"}.get(temperament(mentor), "calls you over")


def _practice_scene(row, lesson, owner, viewer, memory):
    pupil = owner.all_cats[lesson["cat"]]
    teacher = owner.all_cats[row["mentors"][pupil.ID]]
    focus, index = row["focus"], lesson["exercise"]
    passed = lesson["exercise_success"]
    when = "At dawn, " if row["period"] == "dawn" else ""
    if viewer is teacher:
        _, _, _, _, cue, good, bad, _ = DRILL_CHOICES[focus][index]
        name = escape(str(pupil.name))
        start = "At dawn, you" if when else "You"
        return (f"{start} take {name} to the training hollow. “{cue}” "
                + (good if passed else bad).format(learner=name))
    name = escape(str(teacher.name))
    _, cue, good, bad, _ = DRILLS[focus][index]
    parts = [f"{when}{name} {_cue(teacher)} in the training hollow. “{cue}”",
             (good if passed else bad).format(mentor=name), memory]
    return "<br>".join(part for part in parts if part)


def lesson_account(row, owner, game, *, memory="", patrol_text=""):
    """Keep what happened on file for the group. Only the player lived the scene."""
    from .practice_requests import finish

    player = game.clan.your_cat
    leader = escape(str(owner.all_cats[row["leader"]].name))
    names = ", ".join(escape(str(owner.all_cats[i].name)) for i in row["participants"]
                      if i != row["leader"])
    when = " at dawn" if row["period"] == "dawn" else ""
    focus = escape(row["focus"].lower())
    shared = f"{leader} takes {names} to the training hollow{when} for {focus} practice."
    scores = ""
    scene = patrol_text
    for lesson in row["lessons"]:
        cat = owner.all_cats[lesson["cat"]]
        if (not scene and row["focus"] in DRILLS
                and player.ID in (cat.ID, row["mentors"][cat.ID])):
            scene = _practice_scene(row, lesson, owner, player, memory)
        points = "point" if lesson["gain"] == 1 else "points"
        scores += (f"<br>{escape(str(cat.name))}: +{lesson['experience_gain']} experience, "
                   f"+{lesson['gain']} {focus} skill {points}.")
        if lesson["assessment_goal"] is not None:
            scores += f" Assessment experience goal: {cat.experience}/{lesson['assessment_goal']}."
    follow_up = finish(row, owner, game, "")
    if scene and player.ID in row["participants"]:
        # A played patrol already includes each apprentice’s gains.
        row["lesson_view"] = dict(viewer=player.ID, text=scene + ("" if patrol_text else scores) + follow_up)
    return shared + scores + follow_up


def lesson_report(row, viewer):
    view = row.get("lesson_view")
    if (isinstance(view, dict) and view.get("viewer") == viewer.ID
            and viewer.ID in row["participants"] and isinstance(view.get("text"), str)):
        return view["text"]
    return row["summary"]


def remember_game(learner, record, owner, game):
    if learner is not game.clan.your_cat or record.get("demonstration"):
        return ""
    from dialogue.nursery_games import LESSON_GAMES, recollection

    if record["focus"] not in LESSON_GAMES:
        return ""
    saved = getattr(getattr(game.clan, "_ww_journal", None), "extra", {})
    if not saved.get("ww_kit_play"):
        return ""
    from integration.core_features import kit_play

    try:
        archive = kit_play.data(game)
    except (ValueError, TypeError, KeyError):
        # A damaged optional childhood record must not prevent training.
        return ""
    return recollection(record, learner, owner, archive, kit_play.home(game), record["week_tick"])


def reward(patrol, row, owner, game, result, response, *, rng):
    if not getattr(patrol.patrol_event, "_ww_mentor_lesson", False):
        return result
    from scripts.cat.skills import Skill
    from .assessments import experience_target
    from wilder_worlds_core.leadership_journey import change

    path = skill_path(row, game)
    lessons = []
    text = []
    for learner in learners(row, owner):
        mentor = owner.all_cats[row["mentors"][learner.ID]]
        from .mentor_cover import medical_helper

        helper = medical_helper(row, learner, owner)
        skill = next(
            (
                item
                for item in (learner.skills.primary, learner.skills.secondary)
                if item is not None and item.path == path
            ),
            None,
        )
        slot = (
            "primary"
            if learner.skills.primary is None
            else "secondary"
            if learner.skills.secondary is None
            else None
        )
        if skill is None and slot is not None and not helper:
            skill = Skill(path, 0, interest_only=True)
            setattr(learner.skills, slot, skill)
        preparation = patrol.patrol_event._ww_lesson_preparations[learner.ID]
        succeeded = False
        if response != "decline":
            succeeded = (
                bool(getattr(patrol, "_ww_lesson_success", False))
                if learner.ID == patrol.patrol_event._ww_lesson_learner
                else rng.random() < preparation["success_chance"]
            )
        progress = training.lesson_reward(
            row["focus"],
            learner,
            mentor,
            skill,
            path=path,
            rng=rng,
            successful=succeeded,
        )
        for one, two in ((learner, mentor), (mentor, learner)):
            change(
                one,
                two,
                (("trust", 2), ("like", 1)),
                f"{mentor.name} and {learner.name} practised {row['focus'].lower()} together.",
            )
        record = dict(
            moon=game.clan.age,
            week_tick=row["tick"],
            mentor=mentor.ID,
            focus=row["focus"],
            activity=row["id"],
            **progress,
            exercise_success=succeeded,
            lesson_preparation=deepcopy(preparation),
            assessment_goal=experience_target(
                learner, owner.all_cats[learner.mentor] if helper else mentor
            )
            if str(learner.status.rank) == "apprentice"
            else None,
        )
        if row["kind"] == "training":
            record.update(
                exercise=getattr(patrol.patrol_event, "_ww_lesson_exercise", None),
                demonstration=response == "decline",
            )
        if helper:
            record.update(temporary_herb_helper=True, assigned_mentor=learner.mentor)
        record["chance"] = preparation["success_chance"]
        if learner.history.beginning is None:
            learner.history.beginning = {}
        learner.history.beginning[
            "training_hollow" if row["kind"] == "training" else "mentor_field_lesson"
        ] = record
        from .training_checks import note_lesson

        if not helper:
            note_lesson(learner, mentor, game)
        if row["kind"] == "training":
            memory = remember_game(learner, record, owner, game)
            if memory:
                row["_lesson_memory"] = dict(viewer=learner.ID, text=memory)
        memory = getattr(patrol.patrol_event, "_ww_hunt_memory", None)
        if memory and response == "proceed" and learner is game.clan.your_cat:
            learner.history.beginning.setdefault("ww_nursery_hunts", {})[memory["game"]] = dict(
                uid=memory["uid"], caught=succeeded, quarry=memory["quarry"],
            )
            row["hunt_memory"] = dict(viewer=learner.ID, thought=memory["thought"],
                                      text=memory["caught" if succeeded else "missed"])
        lessons.append(dict(cat=learner.ID, **record))
        outcome = (
            "completed the exercise"
            if succeeded
            else "practised with a demonstration"
            if response == "decline"
            else "practised the correction"
        )
        practice = "herb-gathering practice" if helper else "skill practice"
        gains = f"+{progress['experience_gain']} experience, +{progress['gain']} {practice}."
        if row["kind"] == "training" and learner is game.clan.your_cat:
            text.append(gains)
        else:
            text.append(f"{escape(str(learner.name))} {outcome}. {gains}")
    row["lessons"] = lessons
    return (result[0] + "<br><br>" + "<br>".join(text), *result[1:])

from contextvars import ContextVar
from copy import copy, deepcopy
from functools import lru_cache, wraps
import re

from . import ceremony_news, social_news as news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

KEY = "ww_relationship_celebrations"
EVENT = "like_inc_med2"
TEXT = "Both m_c and r_c enthusiastically congratulate another Clanmate on something."
_FRAME = ContextVar("ww_relationship_occasion", default=None)


PRIVATE_LINES = (
    "m_c had a dream about ", "m_c had a good dream about ",
    "m_c had a terrible dream about ", "m_c had a lovely dream about ",
    "m_c had a funny dream about ", "m_c has had a lot of good dreams about ",
    "m_c keeps having bad dreams about ", "m_c hopes ",
    "m_c wonders ", "m_c thinks ", "m_c realizes ", "m_c remembers ",
    "m_c imagines ", "m_c can't stop thinking about ", "m_c believes ",
    "m_c feels like ", "m_c is worried that ", "m_c is afraid that ",
    "m_c dreams about ", "m_c daydreams about ", "m_c wishes ",
    "m_c suspects ", "m_c is thinking about ", "m_c is admiring r_c from afar",
    "m_c stayed up all night thinking ", "m_c doesn't think ", "m_c worries ",
    "m_c can't imagine ", "m_c couldn't imagine ", "m_c is jealous ",
    "m_c is developing a crush ", "m_c is starting to have doubts ",
    "m_c is glad to have ", "m_c is disappointed in ", "m_c never realized ",
    "m_c has a sudden realization ", "m_c immediately thinks ",
    "m_c guiltily wonders ", "m_c guiltily imagines ", "m_c would give it all ",
    "m_c can think of ", "m_c considers ", "m_c likes to think ",
    "m_c wants ", "m_c is faced with a tough decision and wonders ",
    "m_c knows that r_c is hiding ", "m_c can't help but admire ",
    "m_c can't believe ", "m_c can't understand why ", "m_c feels ignored ",
    "The bad dreams that m_c has about ", "Even though r_c is a respectable Clanmate, m_c ",
    "When it comes down to it, m_c doesn't think ", "If it were a life-or-death situation, m_c thinks ",
    "r_c caught a giant piece of prey that m_c wishes ", "r_c gets all the praise that m_c wishes ",
    "r_c blurts out something. m_c wishes ", "m_c sees r_c stumble while hunting and thinks ",
)


IMPRESSIONS = (
    "thought ", "realized ", "would spend ", "is hoping ", "is wondering ",
    "wants, ", "might be reading ", "keeps shyly glancing ", "just noticed ",
    "is nervous sitting ", "can't stop purring when ", "can't stand listening ",
    "can't help but feel ", "can't stop gushing ", "isn't sure ",
    "has a weird feeling ", "has been thinking ", "has noticed ", "doubts ",
    "was convinced ", "is convinced ", "stops and thinks ", "reconsiders ",
    "is still hurt ", "decides to be ", "makes plans in hopes ", "never wants ",
    "doesn't want ", "doesn't believe ", "doesn't trust ", "doesn't understand ",
    "doesn't get why ", "doesn't like ", "doesn't bother to ask ", "struggles to ",
    "is disappointed when ", "is resentful ", "is irritated by ", "is sick of ",
    "is annoyed ", "is upset that ", "is frustrated with ", "resents ", "seethes ",
    "gets a little irritated ", "gets hit with waves of envy ", "tries not to get envious ",
    "is impressed ", "is really impressed ", "isn't impressed ", "is grateful ",
    "is proud ", "admires ", "appreciates ", "always enjoys ", "likes the way ",
    "likes it when ", "is suddenly struck ", "hates the gift ", "is feeling proud ",
    "feels a chill ", "feels a little safer ", "feels bad ", "feels betrayed ",
    "feels extremely unsettled ", "feels the lack ", "feels most like ",
    "feels safe ", "feels giddy ", "feels comfortable ", "is charmed to hear ",
    "calms down when ", "always wants to play as ", "gets tired of hearing ",
)

OBSERVATIONS = (
    "overhears ", "overheard ", "heard ", "notices ", "noticed ", "always notices ",
    "sees r_c ", "sees a ", "sees the ", "saw r_c ", "caught r_c complaining ",
    "catches r_c staring ", "catches r_c doing ", "finds out ", "learns about ",
    "learns that ", "learns how much effort ", "looks at r_c and remembers ",
)

INDIRECT = (
    "For a moment, m_c thought ", "A heavy feeling of guilt weighs on m_c ",
    "Watching r_c ", "When m_c panics ", "An issue becomes benign when m_c ",
    "r_c's laugh reminds m_c ", "r_c keeps pacing around the clearing late at night ",
    "r_c insulted m_c's looks behind ", "r_c has been getting on m_c's nerves ",
    "r_c has a talent that m_c wants ", "r_c is pulled away to do ",
    "m_c is spreading a rumor ", "m_c is complaining that ",
    "The intensity of m_c's resentment ", "Though m_c isn't sure ",
    "Some things have been rough for r_c lately, but m_c admires ",
    "There's something soothing about r_c ", "When r_c addresses the Clan, m_c notices ",
    "After the Gathering, m_c notices ", "On the way home from the Gathering, m_c notices ",
)


ASIDES = {
    "m_c finds the way r_c acts": "You used to be able to relax around r_c. Lately, you keep looking for an excuse to leave.",
    "m_c is put off by r_c": "Is that supposed to be a smile? All you can see are r_c’s teeth.",
    "m_c is discomforted by r_c": "You can’t make out what r_c’s muttering. You tuck your paws under you and try to stop listening.",
    "m_c finds a bit of fluff": "A tuft of fur catches on your paw. It smells of r_c. You tuck it into your nest.",
    "m_c knows r_c will always love": "Even if you got into the worst trouble in the whole world, you’re sure r_c would still love you.",
    "m_c could recognize r_c just": "You know those pawsteps. You don’t even have to turn around to know it’s r_c.",
    "m_c is reevaluating": "If you were in a tight spot, would you still call for r_c first?",
    "m_c is grossed out by": "You wrinkle your nose at r_c. You wish you hadn’t seen that.",
    "m_c is tired of interacting": "There’s r_c again. Is it too late to pretend you’re asleep?",
    "m_c is tired of all the pranks": "You check your nest twice before lying down. You’ve fallen for enough of r_c’s tricks.",
    "m_c can't stand being around": "Even the sound of r_c washing behind one ear is getting on your nerves.",
    "m_c finds fault in everything": "You catch yourself picking holes in everything r_c does. Even the way r_c sits annoys you.",
    "m_c is surprised by r_c being": "You hadn’t expected that little kindness from r_c. It stays with you all day.",
    "m_c is inspired by r_c's confident": "Chin up, tail high. You try walking the way r_c does when there’s nothing to be afraid of.",
    "m_c knows hanging out": "Whenever r_c gets that look, you know you’re in for some fun.",
    "r_c does something endearing": "You catch yourself purring at the way r_c sneezes, then looks round to see who heard.",
    "m_c is always happy to be around": "Funny how much better the day looks once you’ve spotted r_c.",
    "m_c can't wait to be apprentices": "You picture racing out of camp with r_c on your very first patrol. How much longer do you have to wait?",
    "m_c didn't realize how generous": "You watch r_c pass over a plump mouse and take the smallest piece of prey. Maybe you’ve been unfair.",
    "The way r_c jumps to help": "You’re still deciding whether to help when r_c pitches in. You feel a little ashamed of what you thought of r_c.",
    "m_c tried on an accessory": "You try on one of r_c’s old trinkets. How did r_c make it look so good?",
    "m_c is frustrated after finishing": "You spit out the last scrap of stale moss. Wasn’t that supposed to be r_c’s job?",
    "m_c can't stand hearing about": "You’ve heard enough about how much help r_c’s been. You’ve been on your paws since dawn, too.",
    "m_c knows that r_c would be saved": "If the camp flooded and only one of you could be pulled out, you’re afraid it would be r_c.",
    "m_c is motivated by": "You catch a glimpse of r_c’s broad grin. All right. One more try.",
    "m_c is awed by": "Everywhere you look, you can see some small thing r_c has done for the Clan. How do those paws ever get a rest?",
    "m_c is inspired by r_c's passion": "You wonder what it would be like to love your work as much as r_c seems to.",
    "m_c wasn't going to help": "You nearly walk past a gap in the den wall. Would r_c leave it for someone else to fix? You turn back.",
    "m_c watched r_c show": "You listen to the soft murmur of r_c’s voice in the medicine den. Even from here, it’s soothing.",
    "m_c is surprised by how quickly r_c": "You hardly saw r_c’s paws move. One moment there was blood, the next a neat pad of cobwebs.",
    "m_c finds comfort in the quiet": "You breathe in the scent of herbs. It’s so quiet in r_c’s den that you can hear a beetle rustling through the leaves.",
    "m_c always looks at r_c with": "You stretch your legs out as far as they’ll go. Will you ever be as big as r_c?",
    "m_c knows r_c will always do": "You don’t always like what r_c tells you to do. You’re sure it’s to keep you safe, though.",
    "m_c is wowed by how well": "You go over what r_c did today. Could you do it, too?",
    "m_c is amazed at how skilled": "You wish you could slow r_c’s movements down just enough to see how it’s done.",
    "m_c is wowed by how bravely": "You wonder if you’d be as brave as r_c in a fight.",
    "m_c is really surprised that r_c": "You used to think r_c had it easy. Now you’re beginning to wonder what else you missed.",
    "m_c could spend hours listening": "You’ve lost the thread of the story. You just like hearing r_c’s voice.",
    "m_c wouldn't be surprised if r_c": "How would you know if r_c made up a sign from StarClan? The thought leaves you cold.",
    "m_c has faith in r_c": "You start to worry, then remember who you’re counting on. You trust r_c.",
    "m_c knows r_c won't judge": "If you told r_c, you’re pretty sure you wouldn’t get laughed at.",
    "m_c knows r_c will always have time": "Even on the busiest day, you can count on r_c to make a little time for you.",
    "m_c knows that r_c will always bring": "You’re glad r_c went looking for herbs. You can’t remember the last time r_c came back with the wrong leaves.",
    "m_c caught r_c complaining about ": "You hear r_c grumbling about you on the other side of the den. You stop with one paw over the threshold.",
    "m_c heard r_c talking badly about ": "You’d know r_c’s voice anywhere. You wish you’d walked past before you heard the rest.",
    "r_c insulted m_c's looks behind ": "You flatten your ears. Does r_c really think you can’t hear through a wall of brambles?",
    "A Clanmate notices m_c mocking r_c behind ": "You’ve got r_c’s walk down to the last flick of the tail. You’d be mortified if r_c saw you doing it.",
    "m_c is telling jokes about r_c": "You’ve thought of a good joke about r_c. Best keep that one to yourself.",
    "m_c is watching r_c scornfully": "You watch r_c for a while, trying to find one thing you wouldn’t have done differently.",
    "m_c is watching r_c perform ": "You watch r_c drop into a hunting crouch. Almost right. If only that tail would stay still!",
    "m_c shivers after noticing r_c following ": "You slow down. So do the pawsteps behind you. When you glance back, there’s r_c again.",
    "m_c hears r_c purring during a nap": "You can hear r_c purring in that nest all the way from here. It’s making you sleepy.",
    "m_c hears r_c laugh at ": "You’re halfway through rolling your eyes when you hear r_c laugh. Was the joke really that funny?",
    "m_c hears r_c crying over ": "You can just hear r_c crying. Maybe it hurt more than you thought.",
    "m_c takes a bout of bad weather as ": "Thunder rattles the den. For some reason, the first cat you think of is r_c. You hope it’s no omen.",
    "m_c's friend says nice things about r_c": "You try to be pleased for r_c. Just once, though, you’d like to be the one getting all that praise.",
    "m_c always has something good to say about r_c": "You could go on about r_c until moonhigh. You’d better stop before you give yourself away.",
    "m_c talks all the time about r_c": "You catch yourself looking for an excuse to bring up r_c again.",
    "m_c dispels a bad rumor about r_c": "You’re tired of hearing that old story about r_c. Next time, you’ll speak up.",
    "m_c won't stand for slander about r_c": "You can put up with a lot, but you draw the line at telling lies about r_c.",
    "m_c calls out a Clanmate for spreading a rumor about r_c": "You go over what you’ll say if you hear that lie about r_c again. It sounds much braver in your head.",
    "m_c is told about r_c's bravery ": "You try to imagine what you’d have done in r_c’s place. Would you have been that brave?",
    "m_c is thankful for r_c's patience": "You’re glad r_c never makes you feel foolish for needing a little longer.",
    "m_c will do anything to avoid being anywhere near r_c": "You spot r_c across the clearing and take the long way round.",
}


@lru_cache(maxsize=2048)
def private_thinker(line):
    line = line.strip().replace("’", "'")
    if line.startswith(("r_c thinks ", "m_c is the first cat that r_c thinks of ",
                        "r_c doesn't want to apologize ", "r_c has a lot of faith in ",
                        "r_c learns that m_c ", "r_c is gossiping about ",
                        "r_c is spreading a rumor ", "r_c doesn't entertain a rumor ",
                        "r_c doesn't believe m_c when ", "r_c believes in m_c's version ")):
        return "r_c"
    if (line.startswith(PRIVATE_LINES + INDIRECT + tuple(ASIDES) + ("m_c hears a nice story about r_c",))
            or line.startswith("After r_c finished ") and line.endswith(" made a mess.")
            or line.startswith("m_c's Clanmates notice that ") and line.endswith(" a lot about r_c.")):
        return "m_c"
    if not line.startswith("m_c "):
        return None
    action = line[4:]
    if action.startswith(("noticed ", "saw ", "sees ", "notices ", "heard ")) and re.search(
        r"\b(?:and|so|then) (?:asks?|asked|offers?|offered|helps?|helped|tells?|told|says?|said|speaks?|spoke|talks?|talked|joins?|joined)\b"
        r"|\b(?:meow hello|before talking to)\b", action
    ):
        return None
    if (action.startswith(IMPRESSIONS + OBSERVATIONS)
            or action.startswith("catches ") and " staring at r_c" in action
            or action.startswith("feels ") and " jaw drop " in action):
        return "m_c"
    return None


def earlier_thought(text, roles, *, shared_log=False):
    """Identify the observer in an older two-cat interaction without a saved viewpoint."""
    if not isinstance(text, str) or set(roles) != {"m_c", "r_c"}:
        return None
    from html import unescape
    from .name_mentions import name_pattern

    names = {}
    for role, cat in roles.items():
        name = str(getattr(cat, "name", "") or "")
        if name:
            names.setdefault(name, []).append(role)
    line = unescape(text)
    pattern = name_pattern(tuple(names))
    if pattern:
        line = pattern.sub(lambda match: names[match[0]][0], line)
    thinker = private_thinker(line)
    if not thinker and "r_c" in line:
        swapped = {"r_c": "m_c", "m_c": "r_c"}
        reverse = re.sub(r"\b[rm]_c\b", lambda match: swapped[match[0]], line)
        thinker = swapped.get(private_thinker(reverse))
    if thinker:
        if any(len(group) > 1 for group in names.values()):
            return ""
        cat = roles[thinker]
        return str(getattr(cat, "ID", cat))
    if not line.startswith(("m_c ", "r_c ")):
        _, _, rest = line.partition(" ")
        if private_thinker("m_c " + rest) or private_thinker("r_c " + rest):
            return ""
    if not shared_log and re.search(r"\b[Yy]ou(?:r|rself)?\b", line) and not ("m_c" in line and "r_c" in line):
        return ""
    return None


def inner_voice(line, observer, subject):
    from dialogue.voices import disposition, temperament

    line = line.replace("’", "'")
    for opening, words in ASIDES.items():
        if line.startswith(opening):
            return words
    if line.startswith("After r_c finished "):
        return "There’s a scatter of feathers and tiny bones where r_c ate. You pick a feather out of your pelt."
    if line.startswith("m_c's Clanmates notice that "):
        return "How many times have you mentioned r_c today? You’re beginning to lose count."
    stance = disposition(observer, subject)
    close = stance in ("devoted", "close")
    uneasy = stance in ("guarded", "hostile")
    kit = getattr(observer, "moons", 12) < 6
    mates = subject.ID in (getattr(observer, "mate", None) or ())
    if line.startswith("r_c caught a giant piece of prey "):
        if kit:
            return "You spread your paws to show how big a catch you’ll bring home one day. Wider. Wider still. That ought to beat r_c."
        if close:
            return "You’re proud of r_c. You’d just like to know what it feels like to be the one dragging a catch that size into camp."
        if temperament(observer) == "blunt":
            return "Let every cat crowd around r_c today. Tomorrow you’ll bring back something it takes two cats to carry."
        return "You picture the heads turning as you haul that great weight through the entrance. Then you blink, and it’s r_c carrying it again."
    if line.startswith(("r_c gets all the praise ", "m_c is jealous that r_c was praised ")):
        if getattr(observer, "mentor", None) == subject.ID:
            return "Of course r_c deserves the praise. Still, just once, you’d like to hear someone say how well their apprentice is doing."
        if close:
            return "You call out r_c’s name with the others. It comes out a little thin. You’d hoped they’d notice you too."
        return "You wash one paw very thoroughly until the last cat has finished praising r_c."
    if line.startswith("m_c wishes ") and "had r_c's mentor instead" in line:
        return "You watch r_c lean in to catch a quiet word from their mentor. What would it be like to trade places for just one lesson?"
    if line.startswith("m_c hopes ") and "assigned to patrol with r_c tomorrow" in line:
        if mates:
            return "If you’re on the same patrol as r_c tomorrow, you might get the whole walk home together."
        if getattr(observer, "mentor", None) == subject.ID:
            return "Maybe you’ll be on patrol with r_c tomorrow. You’ve been practising, and you want your mentor to see."
        return "You try to look casual as the patrols are sorted out. Please let r_c’s name come just after yours tomorrow."
    if line.startswith("m_c is worried that r_c might be sending the Clan "):
        duty = rank(observer) if getattr(getattr(observer, "status", None), "rank", None) else None
        if duty in ("medicine cat", "medicine cat apprentice"):
            return "You count the empty nests in the medicine den. If the Clan follows r_c, how many will still be empty tomorrow?"
        if duty == "deputy":
            return "You think of the cats you’ll have to send out at dawn. If r_c is wrong, how will you face them?"
        if duty == "leader":
            return "You’ve heard r_c out. Now you have to decide whether following that advice would put your Clan in danger."
        if duty == "elder":
            return "There’s something familiar about the way the Clan falls silent when r_c speaks. You wish you couldn’t remember when you last heard that silence."
        return "One by one, you picture the cats who would follow r_c into trouble. How many would come home?"
    if line.startswith("m_c wonders why they always see r_c out "):
        if close:
            return "There goes r_c again, slipping out of the den in the dark. Is something keeping them awake? You nearly get up to ask."
        return "You keep your chin on your paws. Another night, another glimpse of r_c outside the den. Where do they go?"
    if line.startswith("m_c worries that one of ") and "friends prefers r_c" in line:
        return "You used to know just where to sit beside your friend. Lately you catch yourself checking whether r_c got there first."
    if line.startswith("m_c worries that the Clan trusts r_c "):
        return "If you and r_c gave two different accounts of the same patrol, whose word would the Clan take? You’re afraid you know."
    if line.startswith("m_c sees r_c stumble while hunting "):
        return "One paw goes astray and r_c nearly lands on their nose. You bite back a purr. How can a cat make even that look sweet?"
    if line.startswith("m_c wonders if r_c is trying to avoid "):
        if mates:
            return "You can forgive a missed evening. It’s how relieved r_c looked when duty called that keeps you awake."
        return "There’s always another duty when you ask r_c to stay. Would the answer be different if someone else asked?"
    if line.startswith("m_c worries that r_c isn't being honest "):
        if uneasy:
            return "You’ve started listening for the things r_c leaves out. When did you stop taking their word for it?"
        return "You want to believe every word r_c says about the two of you. Why do you keep wondering whether you heard the whole truth?"
    if line.startswith("m_c worries that r_c will never feel "):
        return "You’ve imagined telling r_c so often that you know every word by heart. It’s the quiet afterwards you can’t bear to imagine."
    if line.startswith("m_c worries r_c has far too much love "):
        return "You love how fiercely r_c cares for the Clan. Sometimes you wonder if there’s room in that heart for you too."
    if line.startswith("m_c is jealous that r_c "):
        if "last Gathering" in line:
            return "You want to ask r_c what happened at the Gathering. You also want to know why you couldn’t have gone instead."
        if "border skirmish" in line:
            return "You’ve heard every detail of the skirmish by now. In your own telling, you’re the one standing on the border in r_c’s place."
        if "border patrol" in line:
            return "You’d give a whisker to be out checking the scent marks this morning. Why did r_c get to go?"
        if "went on patrol without" in line:
            return "You watch r_c leave with the patrol. One backward glance would have been nice."
        if "medicine cat" in line:
            return "What does r_c get to hear behind the leaves of the medicine den? Nobody ever asks you to keep a secret that important."
        if "more attention" in line:
            return "You start to speak, but every ear is turned towards r_c. You close your mouth again."
    if line.startswith(("m_c hears a nice story about r_c", "m_c heard a story about something kind r_c did.")):
        if kit:
            return "You save the softest bit of moss for r_c. You want to do something nice in return."
        if uneasy:
            return "You’re still cross with r_c, but you have to admit it. That was kind."
        return "It’s the little things you like about r_c. You find yourself purring just thinking about them."
    if line.startswith("m_c is wondering what it would be like to grow old"):
        if uneasy:
            return "You try to imagine sharing a nest with r_c for the rest of your life. Would you still be arguing about the same things?"
        if mates and min(getattr(observer, "moons", 0), getattr(subject, "moons", 0)) >= 120:
            return "You used to wonder what it would be like to grow old with r_c. When did you both start picking the sunniest spot in camp?"
        if mates:
            return "You picture r_c beside you in the elders’ den, still stealing the softest bits of moss from your nest."
        return "You try to picture yourself with a graying muzzle. Somehow, r_c is always there beside you."
    if line.startswith(("m_c is developing a crush ", "m_c is hoping that r_c notices ")):
        if mates:
            return "All it takes is a glance from r_c and your ears still get hot."
        if temperament(observer) == "quiet":
            return "You pick a spot where r_c might see you. A moment later you move a little farther back."
        return "You’ve washed the same ear three times. You’re really just waiting for r_c to look your way."
    if line.startswith(("m_c wants, more than anything", "m_c wonders what r_c thinks about mates")):
        if mates:
            return "It’s been a while since you last told r_c how much you love waking up together."
        return "“What would you say if…” You try the words under your breath. It’s easier when r_c can’t hear you."
    if line.startswith("m_c is the first cat that r_c thinks of "):
        return "Whenever something good happens, you find yourself looking for m_c first."
    if line.startswith(("m_c heard a rumor that r_c likes ", "m_c noticed r_c flirting ", "m_c catches r_c staring ")):
        return "You nearly ask r_c if there’s someone else. What if the answer is yes?"
    if line.startswith("m_c overhears r_c tell another cat "):
        return "You catch your name in r_c’s voice. “I think I like…” A gust of wind snatches the rest away. Did you hear that right?"
    if line.startswith(("m_c had a terrible dream ", "m_c keeps having bad dreams ", "The bad dreams that m_c ")):
        if kit:
            return "You wake with your paws tangled in the moss. In your dream, you called and called for r_c, but no sound came out."
        if uneasy:
            return "In your dream, r_c followed you all the way back to camp. You wake up listening for pawsteps."
        return "You wake just as r_c slips out of reach. For a few heartbeats you can still feel the river pulling at your paws."
    if line.startswith(("m_c had a lovely dream ", "m_c had a good dream ", "m_c has had a lot of good dreams ")):
        if kit:
            return "In your dream you beat r_c in a race around camp. You’re still kicking your hind paws when you wake up."
        if mates or close:
            return "You dream of lying beside r_c in a patch of sun. When you wake, you keep your eyes shut a little longer."
        return "You wake up purring. What was so funny in that dream? All you remember is r_c laughing with you."
    if line.startswith("m_c overhears r_c humming "):
        if kit:
            return "You hear r_c humming outside the nursery. You try to hum along and lose your place halfway through."
        return "Somewhere nearby, r_c is humming. By the time the tune stops, you’ve picked it up yourself."
    if line.startswith(("m_c overhears r_c saying something nice ", "m_c overhears r_c saying something kind ")):
        if uneasy:
            return "You hear r_c say your name and brace yourself. A compliment? You prick your ears, but that’s all you catch."
        return "“I’m glad we’ve got {PRONOUN/m_c/object}.” It takes you a moment to realize r_c means you."
    if line.startswith("r_c thinks that m_c isn't so bad"):
        return "You try to remember when m_c stopped getting on your nerves quite so much."
    if line.startswith("r_c thinks m_c is lying "):
        return "You keep going over m_c’s apology. You want to believe it, but something about it bothers you."
    if line.startswith("r_c doesn't believe m_c when "):
        return "You’ve heard m_c’s side of the story. There’s still one part you can’t quite believe."
    if line.startswith("r_c believes in m_c's version "):
        if close or mates:
            return "You know the look m_c gets when there’s a lie coming. You didn’t see it once today."
        return "You keep coming back to what m_c said. It makes more sense than anything else you’ve heard."
    if line.startswith(("m_c suspects r_c lied ", "m_c doubts whether r_c ", "m_c heard an ugly rumor ")):
        if close or mates:
            return "You’ve always trusted r_c. So why are you going over every word of your last conversation?"
        return "You go over what r_c said. There’s something you can’t quite make sense of."
    if line.startswith("r_c learns that m_c told "):
        return "You wish you’d made m_c promise to keep quiet. Maybe you should have kept that last bit to yourself."
    if line.startswith(("r_c is gossiping about ", "r_c is spreading a rumor ")):
        return "You catch yourself wondering who else knows about m_c. Asking around would only spread the story further."
    if line.startswith(("m_c is spreading a rumor ", "m_c considers spreading a rumor ")):
        return "You turn a story about r_c over in your mind. It would be so easy to let it slip."
    return line


def private_scene(game, relation, line):
    """Resolve an unspoken thought before applying any shared encounter effects."""
    role = private_thinker(line)
    if role is None:
        return None
    from .relationship_options import have_met

    if not have_met(relation.cat_from, relation.cat_to):
        return False
    from scripts.event_class import Single_Event

    actors = {"m_c": relation.cat_from, "r_c": relation.cat_to}
    other = "m_c" if role == "r_c" else "r_c"
    from .private_questions import observe

    observe(game, actors[role], actors[other], line)
    words = inner_voice(line, actors[role], actors[other])
    event = Single_Event(relation.adjust_interaction_string(words), ["relation", "interaction"], cat_dict=actors)
    event._ww_event_unknown_fields = {"ww_private_thought": str(actors[role].ID)}
    game.cur_events_list.append(event)
    return True


def valid(row):
    return (
        isinstance(row, dict)
        and set(row)
        == {
            "schema",
            "world",
            "tick",
            "group",
            "first",
            "second",
            "subject",
            "name",
            "ceremony",
            "id",
        }
        and type(row["schema"]) is int
        and row["schema"] == 1
        and type(row["tick"]) is int
        and row["tick"] >= 0
        and all(
            isinstance(row[key], str) and row[key]
            for key in ("world", "group", "first", "second", "subject", "name", "id")
        )
        and len({row["first"], row["second"], row["subject"]}) == 3
        and ceremony_news.valid(row["ceremony"])
        and row["ceremony"]["origin"]["subject"] == row["subject"]
        and row["ceremony"]["origin"]["world"] == row["world"]
        and row["ceremony"]["origin"]["group"] == row["group"]
        and 0 <= row["tick"] - row["ceremony"]["origin"]["tick"] <= 1
        and row["id"]
        == news.seal({key: value for key, value in row.items() if key != "id"})
    )


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
        or any(
            not valid(row)
            or cat.ID not in (row["first"], row["second"], row["subject"])
            for row in value["records"]
        )
    ):
        raise ValueError("The saved ceremony congratulations need review.")
    return value


def shared(row, owner, game):
    if (
        not valid(row)
        or row["world"] != str(game.clan.name)
        or not 0 <= news.tick(game) - row["tick"] <= news.MAX_NEWS_AGE
    ):
        return False
    for key in ("first", "second", "subject"):
        cat = owner.all_cats.get(row[key])
        if cat is None or getattr(cat, "faded", False):
            return False
        saved = (news.history(cat) or {}).get(KEY)
        if (
            not isinstance(saved, dict)
            or saved.get("schema") != 1
            or not isinstance(saved.get("records"), list)
            or row not in saved["records"]
        ):
            return False
    ceremonies = ceremony_news.read(owner.all_cats[row["subject"]])
    return ceremonies is not None and row["ceremony"] in ceremonies["records"]


def account(row):
    # Keep the rest of the ceremony record at home. It can name cats who
    # missed the ceremony and explain why they were in the medicine den.
    return dict(
        kind="congratulations", world=row["world"], tick=row["tick"],
        occasion=row["id"], role=row["ceremony"]["origin"]["role"],
        first=row["first"], second=row["second"], subject=row["subject"],
        name=row["name"],
    )


def verified(origin, owner, game):
    if not isinstance(origin.get("subject"), str):
        return False
    subject = owner.all_cats.get(origin["subject"])
    if subject is None:
        return False
    saved = (news.history(subject) or {}).get(KEY)
    if not isinstance(saved, dict) or not isinstance(saved.get("records"), list):
        return False
    return any(
        isinstance(row, dict) and row.get("id") == origin.get("occasion")
        and shared(row, owner, game) and account(row) == origin
        for row in saved["records"]
    )


def statement(origin, speaker, owner):
    first, second = origin["first"], origin["second"]
    role = origin["role"]
    occasion = (
        "retiring to the elders’ den" if role == "elder"
        else "becoming " + ("an " if role[0] in "aeiou" else "a ") + role
    )
    if speaker in (first, second):
        partner = second if speaker == first else first
        pair = f"{owner.all_cats[partner].name} and I"
    else:
        pair = f"{owner.all_cats[first].name} and {owner.all_cats[second].name}"
    who = "me" if speaker == origin["subject"] else origin["name"]
    return f"{pair} congratulated {who} on {occasion}."


def facts(speaker, owner, game):
    saved = (news.history(speaker) or {}).get(KEY)
    if not isinstance(saved, dict) or not isinstance(saved.get("records"), list):
        return []
    result = []
    for row in saved["records"]:
        if not shared(row, owner, game):
            continue
        actors = [row["first"], row["second"], row["subject"]]
        if speaker.ID not in actors:
            continue
        origin = account(row)
        source = (
            "They came over to congratulate me. I thanked them both."
            if speaker.ID == row["subject"]
            else f"I was there. {row['name']} thanked us both."
        )
        result.append(dict(
            schema=1, uid=news.seal(origin), origin=origin, world=row["world"],
            kind="announcement", private=False, tick=row["tick"], actors=actors,
            title="Congratulations for " + row["name"],
            statement=statement(origin, speaker.ID, owner), source_text=source,
            chain=[], firsthand=True, topic="congratulations", witnesses=actors.copy(),
        ))
    return result


def friendly(one, two):
    relation = one.relationships.get(two.ID)
    return relation is None or min(relation.like, relation.trust) >= 0


def candidates(relation, game):
    from .mediator_crush import present

    first, second = relation.cat_from, relation.cat_to
    owner = type(first)
    group = current_group(first, game.clan)
    if (
        group is None
        or current_group(second, game.clan) != group
        or min(first.moons, second.moons) < 3
        or not all(present(cat, owner, game) for cat in (first, second))
    ):
        return []
    pair = {first.ID, second.ID}
    previous = [*book(first)["records"], *book(second)["records"]]
    pool = []
    for subject in owner.all_cats.values():
        if (
            subject in (first, second)
            or current_group(subject, game.clan) != group
            or not present(subject, owner, game)
            or not all(
                friendly(one, two)
                for other in (first, second)
                for one, two in ((subject, other), (other, subject))
            )
        ):
            continue
        ceremonies = ceremony_news.read(subject)
        if ceremonies is None:
            continue
        for row in ceremonies["records"]:
            if not ceremony_news.valid(row):
                continue
            origin = row["origin"]
            if (
                origin["world"] != str(game.clan.name)
                or origin["group"] != group
                or origin["subject"] != subject.ID
                or origin["role"] != rank(subject)
                or not 0 <= news.tick(game) - origin["tick"] <= 1
                or any(
                    old["ceremony"]["id"] == row["id"]
                    and {old["first"], old["second"]} == pair
                    for old in previous
                )
            ):
                continue

            book(subject)
            pool.append((subject, deepcopy(row)))
    return pool


def install(cls, game, rng):
    if getattr(cls, "_ww_ceremony_occasions", False):
        raise ValueError("Ceremony congratulations are already installed")
    native_filter = cls.get_relevant_interactions
    native_adjust = cls.adjust_interaction_string
    native_start = cls.start_interaction

    @wraps(native_filter)
    def choose(relation, possible_interactions, intensity=None):
        result = []
        for row in native_filter(relation, possible_interactions, intensity):
            if row.id != EVENT or TEXT not in row.interactions:
                result.append(row)
                continue
            pool = candidates(relation, game)
            detached = copy(row)
            detached.interactions = list(row.interactions)
            if pool:
                detached._ww_ceremony_context = pool
            else:
                detached.interactions.remove(TEXT)
            if detached.interactions:
                result.append(detached)
        return result

    @wraps(native_adjust)
    def render(relation, string):
        from . import camp_news

        frame = _FRAME.get()
        if frame is not None and frame["relation"] is relation and isinstance(string, str):
            frame["private"] = private_thinker(string)
        if (
            frame is not None and frame["relation"] is relation
            and camp_news.CHATS.get(getattr(relation.chosen_interaction, "id", None)) == string
        ):
            pair = camp_news.exchange(
                relation.cat_from, relation.cat_to, type(relation.cat_from), game
            )
            if pair:
                frame["exchange"] = pair
                frame["chat"] = native_adjust(relation, "m_c and r_c stop to chat.")
                return frame["chat"]
            return native_adjust(relation, "m_c and r_c spend a little time chatting.")
        pool = getattr(relation.chosen_interaction, "_ww_ceremony_context", None)
        if (
            string != TEXT
            or not pool
            or frame is None
            or frame["relation"] is not relation
        ):
            return native_adjust(relation, string)
        subject, ceremony = rng.choice(pool)
        role = ceremony["origin"]["role"]
        occasion = (
            "retiring to the elders’ den"
            if role == "elder"
            else "becoming " + ("an " if role[0] in "aeiou" else "a ") + role
        )
        frame["source"] = dict(
            schema=1,
            world=str(game.clan.name),
            tick=news.tick(game),
            group=current_group(subject, game.clan),
            first=relation.cat_from.ID,
            second=relation.cat_to.ID,
            subject=subject.ID,
            name=str(subject.name),
            ceremony=ceremony,
        )
        frame["source"]["id"] = news.seal(frame["source"])
        return native_adjust(
            relation,
            "m_c and r_c congratulate "
            + str(subject.name)
            + " on "
            + occasion
            + ". "
            + str(subject.name)
            + " thanks them for their kind words.",
        )

    @wraps(native_start)
    def execute(relation):
        frame = dict(relation=relation, source=None)
        token = _FRAME.set(frame)
        before, log_before = len(game.cur_events_list), len(relation.log)
        try:
            result = native_start(relation)
            if frame.get("private"):
                for event in game.cur_events_list[before:]:
                    roles = getattr(event, "cat_dict", None) or {}
                    if ("interaction" in event.types and roles.get("m_c") is relation.cat_from
                            and roles.get("r_c") is relation.cat_to):
                        fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
                        fields["ww_private_thought"] = str(roles[frame["private"]].ID)
                        event._ww_event_unknown_fields = fields
            if "exchange" in frame:
                from . import camp_news

                pair = frame["exchange"]
                events = [
                    event for event in game.cur_events_list[before:]
                    if {pair[0].ID, pair[1].ID} <= set(event.cats_involved)
                    and "interaction" in event.types
                ]
                if len(events) == 1:
                    camp_news.finish(pair, events[0], relation, log_before, game, frame["chat"])
                return result
            row = frame["source"]
            if row is None:
                return result
            if not valid(row):
                raise ValueError("The congratulations lost their completed ceremony.")
            events = [
                event
                for event in game.cur_events_list[before:]
                if {row["first"], row["second"]} <= set(event.cats_involved)
            ]
            if len(events) != 1:
                raise ValueError("The congratulations have no exact published event.")
            subject = type(relation.cat_from).all_cats[row["subject"]]
            people = (relation.cat_from, relation.cat_to, subject)
            event = events[0]
            event.cats_involved = list(
                dict.fromkeys([*event.cats_involved, subject.ID])
            )
            fields = deepcopy(getattr(event, "_ww_event_unknown_fields", {}))
            fields[KEY] = deepcopy(row)
            event._ww_event_unknown_fields = fields
            for cat in people:
                value = deepcopy(book(cat))
                value["records"].append(deepcopy(row))
                history_beginning(cat)[KEY] = value
            for other in people[:2]:
                for one, two in ((subject, other), (other, subject)):
                    edge = one.relationships.get(two.ID) or one.create_one_relationship(
                        two
                    )

                    edge.like += 1
            from .camp_news import share_catch

            share_catch(subject, people[:2], row, event, game)
            if game.clan.your_cat not in people:
                game.cur_events_list.remove(event)
                relation.log[log_before:] = [
                    "A conversation affected this relationship."
                    for _ in relation.log[log_before:]
                ]
            else:
                from .relationship_memories import moment

                moment(game, people, event, "ceremony_congratulations", row["id"], rng)
                player = game.clan.your_cat
                if player is not subject:
                    fact = next(
                        (
                            fact
                            for fact in ceremony_news.facts(
                                subject, type(subject), game
                            )
                            if fact["origin"]["ceremony"]
                            == row["ceremony"]["origin"]["ceremony"]
                            and fact["tick"] == row["ceremony"]["origin"]["tick"]
                        ),
                        None,
                    )
                    # Congratulating a new warrior doesn't mean you heard
                    # the healer's announcement at the ceremony itself.
                    if (
                        fact is not None
                        and "absence_contract" not in fact["origin"]
                        and not news.knows(player, fact["uid"])
                    ):
                        if not news.heard(subject, player, type(subject), game, fact):
                            raise ValueError(
                                "The personally heard ceremony news could not be saved."
                            )
            return result
        finally:
            _FRAME.reset(token)

    cls.get_relevant_interactions = choose
    cls.adjust_interaction_string = render
    cls.start_interaction = execute
    cls._ww_ceremony_occasions = True

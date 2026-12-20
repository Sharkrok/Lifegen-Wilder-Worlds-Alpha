from typing import NamedTuple


class Guest(NamedTuple):
    role: str
    log: str
    effects: tuple[dict[str, int], dict[str, int]]


class Visit(NamedTuple):
    role: str
    text: str
    log: str
    effects: tuple[dict[str, int], dict[str, int]]
    guest: Guest | None = None
    third: Guest | None = None


SUPPORT = ({"like": 1}, {"trust": 2, "comfort": 1})
PLAY = ({"like": 2}, {"like": 1})
CARE = ({"comfort": 2, "trust": 1}, {"like": 1})
LESSON = ({"trust": 2}, {"like": 1})
REBUFF = ({"comfort": -2}, {})
TEASE = ({"like": -2}, {})
NO_CHANGE = ({}, {})
SQUABBLE = ({"comfort": -1}, {"like": -1})
HURT = ({}, {"comfort": -2, "trust": -1})


def solo(text):
    return Visit("", text, "", NO_CHANGE)


def watch(role, text, guest=None, third=None):
    return Visit(role, text, "", NO_CHANGE, guest, third)


CAMP = {
    "general1": solo(
        "You roll a scrap of moss between your paws until it’s perfectly round. "
        "One good swat and it’s gone. You spend the rest of the morning fishing it out of a crack."
    ),
    "general2": solo(
        "You’ve caught your first prey! You hold up your paw to show the whole camp. "
        "The beetle takes one look at its chance and flies away."
    ),
    "general3": solo(
        "You’re wide awake. You turn over. Still awake. What if you put your head "
        "where your tail was? Now you’re wide awake at the other end of the nest."
    ),
    "general4": Visit(
        "kitten",
        "r_c:0 gives the signal. You spring out together and land on r_c:1’s paws. "
        "“Help!” r_c:1 flops onto the ground. “I’ve been caught!”",
        "{player} and {contact} sprang an ambush at the camp entrance.", PLAY,
        Guest("warrior", "{contact} let {player} win a play fight.", PLAY),
    ),
    "general11": Visit(
        "playmate",
        "You’ve been hiding so long that r_c:0 has stopped calling your name. "
        "You stick your head out. A nose touches yours. “Found you.”",
        "{contact} found {player} during a game of hide-and-seek.", PLAY,
    ),
    "general18": Visit(
        "older",
        "You dart across the path to the fresh-kill pile. r_c:0 tries to step over "
        "you and lands in a heap. “Sorry!” you squeak from under one hind leg.",
        "{contact} tripped over {player} on the way to the fresh-kill pile.", ({"comfort": -1}, {}),
    ),
    "general23": solo(
        "You sit down and your paws vanish. You stand up. There they are. "
        "You try sitting down very slowly to catch them at it."
    ),
    "general32": solo(
        "The nursery feels smaller every day. How far could you run out there "
        "before you had to turn around?"
    ),
    "assertive36": solo(
        "You’ve almost caught your tail when the ground tips sideways. "
        "You lie still until the nursery stops going round."
    ),
    "assertive38": Visit(
        "elder",
        "“How big was it? Did it bite? Can I see the scar?” "
        "r_c:0 twitches a whisker. “Shall I tell the story or will you?”",
        "{player} kept interrupting {contact}’s story with questions.", ({"like": 1}, {}),
    ),
    "assertive40": Visit(
        "apprentice",
        "“Going hunting, little one?” r_c:0 flicks the leaf off your back. "
        "“When I’m a warrior,” you announce, “I’ll catch twice as much as you.”",
        "{player} challenged {contact} to a hunting contest someday.", ({"respect": 1}, {"like": 1}),
    ),
    "assertive41": Visit(
        "kitten",
        "“Invader!” you yowl. r_c:0 has taken your nest. You dive in headfirst "
        "and the two of you roll straight out the other side.",
        "{player} and {contact} fought a pretend battle over a nest.", PLAY,
    ),
    "assertive43": solo(
        "You’ve found a gap behind the nursery. There’s just room for a kit, "
        "provided you don’t mind going backward all the way out."
    ),
    "assertive44": Visit(
        "kitten",
        "“It’s only a scratch,” you tell r_c:0. “I know,” comes the snuffly reply. "
        "“It’s my scratch.”",
        "{player} made light of a scratch that hurt {contact}.", HURT,
    ),
    "assertive46": Visit(
        "playmate",
        "“Look where you’re putting your paws!” r_c:0 jumps back. "
        "You’d been watching that ant drag a crumb halfway across camp. Now you can’t find either.",
        "{player} snapped at {contact} over an ant.", SQUABBLE,
    ),
    "brooding47": solo(
        "You settle into a patch of shade where you can see the camp entrance. "
        "After a while you can tell who’s coming by the sound of their paws."
    ),
    "brooding48": solo(
        "The kit in the puddle looks cross. You touch noses and a hundred little "
        "pieces of sky swim between you."
    ),
    "brooding49": Visit(
        "warrior",
        "“Something wrong?” r_c:0 asks. You shake your head. “I just wanted "
        "somewhere quiet.” With a nod, r_c:0 leaves you the spot.",
        "{contact} gave {player} some quiet when they asked for it.", ({"trust": 1}, {}),
    ),
    "brooding50": watch(
        "kitten",
        "r_c:0 is racing in circles, purring so hard you can hear it from your nest. "
        "You try to remember the last time you felt like that.",
    ),
    "brooding51": solo(
        "You tear a leaf in half, then in half again. You’re still thinking about "
        "the same thing when there’s hardly any leaf left."
    ),
    "brooding52": Visit(
        "warrior",
        "“You’d look sweeter with a smile,” r_c:0 tells you. You show every one of your teeth.",
        "{contact} told {player} to smile and got a snarl instead.", TEASE,
    ),
    "brooding54": Visit(
        "kitten",
        "You hold the feather just out of reach. “Jump higher!” r_c:0 stops trying. "
        "Now you’re standing there with a feather and nobody to play with.",
        "{player} kept a feather away from {contact} until the game stopped being fun.", HURT,
    ),
    "brooding55": solo(
        "You try to picture a nursery on the far side of the border. "
        "Would there be a place for you there? Would you want it?"
    ),
    "brooding56": Visit(
        "kitten",
        "r_c:0 shows you a sore paw. You barely look. “I’ve had worse.” "
        "The paw disappears under a tail.",
        "{player} brushed off {contact}’s sore paw.", HURT,
    ),
    "cool58": Visit(
        "elder",
        "You’re tracing circles in the dirt when r_c:0 falls silent. “Go on,” you say. "
        "“I finished a little while ago.”",
        "{contact} noticed {player} drifting off during a story.", ({}, {"comfort": -1}),
    ),
    "cool59": solo(
        "There’s a tiny tuft of fur missing from your flank. You smooth the fur around it "
        "the wrong way. There. Now it looks like a proper battle scar."
    ),
    "cool62": watch(
        "warrior",
        "“That kit could charm a bird right out of a tree.” You prick your ears. "
        "r_c:0 is looking straight at you. You give your best little purr.",
    ),
    "cool63": Visit(
        "queen",
        "“I’ll stay where you can see me,” you promise. r_c:0 glances at the clearing. "
        "“All right. If I can’t see your tail, you’re coming straight back.”",
        "{player} promised {contact} to stay in sight while playing.", LESSON,
    ),
    "cool65": Visit(
        "kitten",
        "r_c:0 and r_c:1 both want to be leader. “Fine,” you say. "
        "“I’ll be a tick. Which of you wants me first?” That ends the quarrel.",
        "{player} made {contact} laugh in the middle of a quarrel.", PLAY,
        Guest("kitten", "{player} made {contact} laugh in the middle of a quarrel.", PLAY),
    ),
    "cool67": watch(
        "kitten",
        "r_c:0 is still picking burrs out of a nest. You take a good look at yours. "
        "Nobody ever puts burrs in yours.",
    ),
    "upstanding68": Visit(
        "queen",
        "“Who eats first?” asks r_c:0. “Kits and elders.” You consider this. "
        "“What if the kit’s already had two mice?”",
        "{contact} taught {player} who eats first under the warrior code.", LESSON,
    ),
    "upstanding70": watch(
        "leader",
        "You peek into the leader’s den. r_c:0 makes the whole place look small. "
        "You stretch up on your toes and try to see over the edge of the nest.",
    ),
    "upstanding71": Visit(
        "apprentice",
        "“Just one battle move?” you beg. r_c:0 sighs. “All right. Try to knock "
        "me over.” You push until your paws slip. How does an apprentice get so heavy?",
        "{contact} showed {player} how to brace for a shove.", LESSON,
    ),
    "upstanding72": watch(
        "deputy",
        "You’ve worked it all out. First you’ll train with r_c:1. Then one day "
        "r_c:0 will be leader and pick you for deputy. You’d better practice looking busy.",
        Guest("warrior", "", NO_CHANGE),
    ),
    "upstanding73": Visit(
        "kitten",
        "“You’re out! I touched your tail!” r_c:0 insists tails don’t count. "
        "You kick the mossball into the brambles. Now nobody gets to play.",
        "{player} and {contact} fell out over the rules of a game.", SQUABBLE,
    ),
    "upstanding74": solo(
        "You’ve learned three bird calls by heart. You try the shortest one. "
        "Somewhere above the nursery a bird answers, and you nearly swallow your tongue."
    ),
    "upstanding75": Visit(
        "deputy",
        "“I’m ready for patrol!” you tell r_c:0. “Good. Take the nursery entrance. "
        "Tell me if anything gets past you.” You’ve counted six ants already.",
        "{contact} gave {player} a turn at guarding the nursery.", LESSON,
    ),
    "upstanding76": Visit(
        "kitten",
        "“You’re supposed to run away!” you protest. r_c:0 sits down. "
        "“I’m the badger. You run away.” That isn’t how you wanted the story to go.",
        "{player} and {contact} disagreed about how to play badger.", SQUABBLE,
    ),
    "introspective77": Visit(
        "elder",
        "“How do you know which star is which cat?” you ask r_c:0. "
        "“I don’t. I tell them all goodnight, just in case.”",
        "{contact} and {player} talked about the stars.", LESSON,
    ),
    "introspective78": Visit(
        "elder",
        "“Do kits go to the Dark Forest for being bad?” you whisper. "
        "r_c:0 puts down a paw to stop your tail lashing. “What have you done, little one?” "
        "You mumble something about a beetle. “Oh, I think you’re safe.”",
        "{contact} reassured {player} about the Dark Forest.", CARE,
    ),
    "introspective79": solo(
        "A cloud shaped like a crouching cat inches across the sky. "
        "You wait for it to pounce. By the time it reaches the sun it’s a fish."
    ),
    "introspective80": Visit(
        "elder",
        "“Were you ever scared on patrol?” you ask r_c:0 in the elders’ den. "
        "“Once I jumped so high at a falling leaf I came down in a thornbush.”",
        "{contact} told {player} about a fright on patrol.", LESSON,
    ),
    "introspective82": Visit(
        "warrior",
        "“You’ve got an elder’s head on those little shoulders,” r_c:0 says. "
        "You feel behind your ears, just to be sure.",
        "{contact} teased {player} about sounding like an elder.", ({"like": 1}, {"like": 1}),
    ),
    "introspective83": Visit(
        "deputy",
        "“Who tells you what to do if the leader’s asleep?” you ask r_c:0. "
        "“I decide.” “And if you’re asleep too?” A whisker twitches. “Then it can wait.”",
        "{player} asked {contact} who gives orders when everyone is asleep.", LESSON,
    ),
    "neurotic87": watch(
        "leader",
        "You’re staring at r_c:0 when those eyes turn your way. You duck back "
        "into the nursery so fast you catch an ear on the way in.",
    ),
    "neurotic89": solo(
        "Something long and crooked creeps across the nursery wall. You hold your breath. "
        "It stops. You twitch your tail. So does the shadow."
    ),
    "neurotic90": watch(
        "kitten",
        "You’re all set to ask r_c:0 if you can play too. By the time you’ve worked out "
        "how to say it, the game’s nearly over.",
    ),
    "neurotic91": Visit(
        "elder",
        "r_c:0 does such a good impression of a snoring badger that you get the hiccups. "
        "Every time you draw breath, there’s another snort.",
        "{contact} made {player} laugh with a badger impression.", PLAY,
    ),
    "neurotic92": Visit(
        "older",
        "“You go first,” you tell r_c:0. One paw goes into the puddle. Nothing happens. "
        "You try it too. The water’s cold enough to make your toes curl.",
        "{contact} helped {player} brave a puddle.", CARE,
    ),
    "neurotic93": solo(
        "You let out a squeal and fling the crawling thing off your shoulder. "
        "It floats gently to the ground. A bit of fluff."
    ),
    "neurotic95": Visit(
        "warrior",
        "“What do you want to be when you grow up?” r_c:0 asks. You open your mouth. "
        "“Do I have to pick today?”",
        "{contact} asked {player} about growing up.", ({"like": 1}, {"like": 1}),
    ),
    "silly97": watch(
        "leader",
        "You puff out your chest like r_c:0. “Let all cats old enough to catch their own "
        "tails come here!” Beside you, r_c:2 does a very good impression of r_c:1 trying to look stern.",
        Guest("deputy", "", NO_CHANGE),
        Guest("kitten", "{player} and {contact} pretended to run the Clan.", PLAY),
    ),
    "silly99": Visit(
        "mediator",
        "“Can I go with you next time you cross the border?” you ask r_c:0. "
        "“Can you keep a secret?” You nod. “Then don’t tell anyone you asked me to take a kit out of camp.”",
        "{player} asked to go with {contact} on a visit across the border.", ({"respect": 1}, {}),
    ),
    "silly100": solo(
        "You’ve decided to stay up until morning. It’s easy. You’ve hardly even blinked. "
        "So how did the sun get up there?"
    ),
    "silly101": Visit(
        "mediator",
        "“What does a mediator do?” you ask r_c:0. “Suppose two kits want the same feather. "
        "How would you settle it?” “I’d take it.” “And that’s why they ask me.”",
        "{contact} explained a mediator’s work to {player} with a feather.", LESSON,
    ),
    "silly102": Visit(
        "queen",
        "“Noses down. Tails still. No talking!” you order r_c:1 in your best imitation "
        "of r_c:0. “You forgot one,” r_c:0 murmurs. “Eyes shut.”",
        "{player} copied {contact} at bedtime.", PLAY,
        Guest("kitten", "{player} tried putting {contact} to bed.", PLAY),
    ),
    "stable103": watch(
        "leader",
        "You watch r_c:0 cross the clearing and try to imagine your apprentice name "
        "in that voice. You mouth it once, just to hear how it fits.",
    ),
    "stable104": watch(
        "kitten",
        "You’ve smoothed every hair into place. r_c:0 still has moss behind one ear. "
        "You check your own ears again.",
    ),
    "stable105": Visit(
        "warrior",
        "r_c:0 puts a paw straight into the hole you dug. “Sorry!” you gasp. "
        "“I’ll fill it in!” A glance around the clearing. “All of them?”",
        "{player} offered to fill in the holes that tripped {contact}.", ({"respect": 1}, {}),
    ),
    "stable106": watch(
        "leader",
        "You hear r_c:0 say the word ‘apprentice’ and edge a little closer. "
        "Was that your name? No. Just a sneeze.",
    ),
    "stable107": Visit(
        "apprentice",
        "“Try putting one paw down at a time,” r_c:0 whispers. "
        "You creep up on a leaf. It doesn’t hear a thing.",
        "{contact} taught {player} how to creep up on prey.", LESSON,
    ),
    "sweet109": Visit(
        "kitten",
        "r_c:0 is watching the mossball roll back and forth. You give it a good whack "
        "in that direction. “Your turn!” It comes flying back and hits you on the nose.",
        "{player} invited {contact} to play mossball.", PLAY,
    ),
    "sweet110": Visit(
        "elder",
        "You’ve heard this one before. When r_c:0 pauses to remember what came next, "
        "you whisper the first few words. The story gets going again.",
        "{player} helped {contact} remember the next part of a story.", SUPPORT,
    ),
    "sweet111": Visit(
        "apprentice",
        "You carry a mouthful of moss all the way to the elders’ den for r_c:0. "
        "There’s hardly a scrap left when you get there. “Good,” says r_c:0. “Just enough for the corners.”",
        "{player} helped {contact} carry moss.", SUPPORT,
    ),
    "sweet112": Visit(
        "healer",
        "r_c:1 slips and scrapes a paw. You race to fetch r_c:0. "
        "“Show me where it hurts.” You’re halfway through pointing when you realize the question wasn’t for you.",
        "{player} fetched {contact} to look at a scraped paw.", ({"respect": 1}, {"like": 1}),
        Guest("kitten", "{player} went for help when {contact} scraped a paw.", SUPPORT),
    ),
    "unabashed114": solo(
        "The middle of the clearing is the best place to play. Every few heartbeats "
        "you have to flatten yourself to let a pair of paws go over your head."
    ),
    "unabashed115": Visit(
        "healer",
        "You flop down outside the medicine den with a terrible groan. r_c:0 rushes out. "
        "You can’t keep from giggling. “Next time, just ask me to come and play.”",
        "{player} gave {contact} a fright by pretending to be hurt.", ({}, {"trust": -1}),
    ),
    "unabashed116": Visit(
        "apprentice",
        "“You’re doing it wrong!” you call to r_c:0. The next swipe stops halfway. "
        "“Show me, then.” You hadn’t thought that far ahead.",
        "{player} interrupted {contact}’s battle practice.", ({}, {"comfort": -1}),
    ),
    "unabashed117": Visit(
        "older",
        "“Has your nose always been that big?” you ask r_c:0. "
        "“It looks smaller from farther away. Try it.”",
        "{player} asked {contact} about the size of their nose.", ({}, {"like": -1}),
    ),
    "unabashed118": Visit(
        "queen",
        "“Who dug all the moss out?” asks r_c:0. “Me,” you say. "
        "“Thank you for telling me. Now put it back.”",
        "{player} told {contact} the truth about the missing moss.", ({}, {"trust": 2}),
    ),
    "unabashed119": Visit(
        "kitten",
        "“Beetlebrain!” calls r_c:0. You quite like the sound of that. "
        "“Beetlebrain the Great,” you correct. “Get it right.”",
        "{player} turned {contact}’s insult into a grand new name.", ({"like": 1}, {}),
    ),
    "unabashed123": Visit(
        "queen",
        "r_c:0 pulls a thorn out of your fur. “Any more?” You turn around. "
        "There’s a long sigh behind you.",
        "{contact} picked thorns out of {player}’s fur.", CARE,
    ),
    "unlawful124": Visit(
        "queen",
        "r_c:0 is explaining the warrior code. You pin a rolling mossball under one paw. "
        "“What was the last rule?” “No playing mossball during the warrior code?”",
        "{player} lost track of {contact}’s lesson.", ({}, {"respect": -1}),
    ),
    "unlawful126": solo(
        "You poke your nose through a gap at the camp entrance. The wind brings so many "
        "strange scents at once that you sneeze yourself backward."
    ),
    "unlawful127": Visit(
        "queen",
        "r_c:0 is halfway through a story about the Clan’s first leader when r_c:1 "
        "catches your eye. You cross yours. A snort gives you both away.",
        "{player} interrupted {contact}’s story by pulling faces.", ({}, {"comfort": -1}),
        Guest("kitten", "{player} made {contact} snort during a story.", PLAY),
    ),
    "unlawful130": Visit(
        "kitten",
        "You throw yourself down beside r_c:0 and yowl, “Ow! My tail!” "
        "“I didn’t even touch you!” The look on that face makes you wish you’d picked a different trick.",
        "{player} tried to get {contact} blamed for hurting their tail.", ({}, {"trust": -3, "like": -1}),
    ),
    "unlawful132": Visit(
        "queen",
        "“Can I go out in the clearing now?” r_c:0 closes both eyes. "
        "“If I say yes, will you stop asking?” You’re out before the last word.",
        "{player} pestered {contact} for a turn in the clearing.", ({}, {"comfort": -1}),
    ),
    "unlawful133": solo(
        "You stamp on a line of ants. Each time they find a way around your paw, "
        "you put it down again. Soon you’re waiting for an ant that never comes."
    ),
    "unlawful134": Visit(
        "healer",
        "“Do you have to taste every leaf?” you ask r_c:0. "
        "“Only the ones I want to spit out again.”",
        "{player} asked {contact} about learning herbs.", LESSON,
    ),
    "rare135": solo(
        "A white streak tears across the sky. Then two more. You hold your breath "
        "and wait for the stars to come tumbling into camp."
    ),
    "rare136": solo(
        "You dream you’re standing in a ring of stars. A voice calls your warrior name. "
        "You know it’s yours, but when you wake you can’t remember a single sound of it."
    ),
    "rare137": solo(
        "In your dream, wet pawprints cross the nursery floor. You put your paw in one. "
        "It fits. You wake with all four paws tucked tightly under you."
    ),
    "rare139": solo(
        "You can feel eyes on the back of your neck. You turn around fast enough to "
        "make your head spin. Only your own shadow turns with you."
    ),
    "shunned140": watch(
        "warrior",
        "You take a step toward r_c:0. One ear turns your way. You wait for the rest "
        "of the face to follow. It never does.",
    ),
    "shunned142": watch(
        "older",
        "You catch your name in a whisper from r_c:0. After that, no matter how high "
        "you prick your ears, all you hear is the rustle of bedding.",
    ),
    "shunned143": watch(
        "older",
        "As you cross the clearing, r_c:0 shifts a tail out of your way. "
        "There’s enough room for three kits to pass.",
    ),
    "shunned144": watch(
        "kitten",
        "r_c:0 hears you at the nursery entrance. The little face that peeked out "
        "a moment ago disappears under a tail.",
    ),
    "shunned147": watch(
        "apprentice",
        "You’ve nearly caught up with r_c:0 when the apprentice crosses the clearing "
        "to walk on the other side.",
    ),
    "shunned149": Visit(
        "queen",
        "“Gently,” r_c:0 warns when you reach for the mossball. You let it roll past. "
        "You hadn’t even touched it yet.",
        "{contact} warned {player} before the game had even started.", REBUFF,
    ),
    "shunned150": solo(
        "You roll the mossball to the other side of the nursery. "
        "After a while you go and roll it back."
    ),
    "shunned152": solo(
        "You’ve found a place at the edge of camp where you can sit for ages "
        "without anyone asking why you’re there."
    ),
}


ORIGINAL = {
    "general1": "8a05d11b3d3483745bb11ddabd6095ccb50858618c31f085b9fb9e310303a582",
    "general2": "01d445349a089f4499171eabd7b6f802b4086a909813e3564284dd686e9f94ba",
    "general3": "8042081756c9c5e1ba0486568284a15a3548d820a54b1d02b6d1e0f43c920c72",
    "general4": "fd25e7ed18317b37d1eaf48dd32a11ba8fc34afd109936cc656dfa2856a10ba7",
    "general11": "65b2795608b42ececcc77a641a46bb19f9b458fb4f5cc430aedf4aa8f2d5186f",
    "general18": "e220d8aa2bbb2c6f31872c8d7e120d9a309810bd101c3db5dca050b219b64f98",
    "general23": "3ff4dfd583c146a02002488288bd80901a782c1fd45c534dcea6e96f1c9d18d3",
    "general32": "9a350c131a48155ed7c562136573c3d9c743a7432cf7ec0ee799de931fba36a1",
    "assertive36": "029e5a2e832f20a0cba8a6f5e40d39d7621a287a815197c93737a91ba9ce0cfc",
    "assertive38": "3e01b7d87c756a66dbf6e7ab0809f5912ec4fccdc8bc3fd6eb5b9e5e31a0f00e",
    "assertive40": "22a2122e9395e23d41265aa935bc234c504f9bbabbc6a72226671dac16896f2a",
    "assertive41": "cd0a9688585be84b37497c8767e72957538e0a38b11fb541daf377fd4defe58c",
    "assertive43": "62e5c3c0af0c6e277ec21f48405cabbe00ad4215bf86615379caba5a54bb8ea8",
    "assertive44": "977fd7aaaddd9312e50ba75063af9a4d69eb1435f3d1ab5c41e5c2efbcea8188",
    "assertive46": "21e9fbeecf4f3505af83b830d47b2cd20ca125119658eeaf8947598641fb5ba1",
    "brooding47": "c6c0c404fb263922eac7ab47a0bc076851daa4f520200c732d45e00d4768d74f",
    "brooding48": "418938a74f1f8963bf423230e16f19775df3b951730b15f7728831bf3e6d39d3",
    "brooding49": "ddb5ac9ed59365fe01d97dbe4049c19fd4dadf9ffc0c0c9f647abd712d86725a",
    "brooding50": "fe4df613eb00036bb1e8bab87220a7794a1453f439b73e96eb9c133b3edd0ba7",
    "brooding51": "1a1d7f49ea8b54ece8bf87a27836346193eba57f271078627b5de4dbf2ffb9d7",
    "brooding52": "b9467689ee3ed7a7bc7c03d3ea909da98d5751e01c3a7f083b3b2875bb75db53",
    "brooding54": "eb979d40ed301573ddc835e0ca14ddf458e34f230b0df59c79aaf499aaba74b2",
    "brooding55": "cca6aa7281e01b52c9316e54cf941dd34262a647d72daa301520e7da963cab9e",
    "brooding56": "41935ec7ee30cdf4832f42e5875e3d3eb2a206c8f7e064a1a7e1ab02bacf8ed1",
    "cool58": "dc6555b12747b1408e29f0a0cc5f0515fd481abbdb8913192c2f7c2cb5b67353",
    "cool59": "07341faed3ebd9cb3ec8df781a5ecc03a2fca75fc1bd40467aa4f997fbc80cf5",
    "cool62": "b46f80d4d60d4952dc08d92cbd5a429cc3d7b63762153be455e6086a5ed7df3e",
    "cool63": "47d010dc76dd5956feb3091a5432906ed1892f3b9d991ecce47ffc40a82896ca",
    "cool65": "b10cd7142016b393507d29882bc104ec38e821361dab2631006ccd57efb12130",
    "cool67": "e3ba2c5b6342f9eab257dd884280c8601a576f05decfff65d1db3ca4a67e7906",
    "upstanding68": "17d7fb59f6eff82eb79686fa8f6de0514be53590b2b01b344515de836b797316",
    "upstanding70": "51834f13f5d92293604e2706cefd1c29c1e318ba8d9c9c8f547e462f775a36f7",
    "upstanding71": "80ba6ff4f7fd02a529d1745e02bbc96954d7113b8c1b9814ad6509b00e04901e",
    "upstanding72": "f4d0a07110c0cb77204e0b5d29c9b15e186303db3a8b2b1318b595e5284aafb3",
    "upstanding73": "8c764da0ba4d6f25cc099595f40b5e75583569d95797f77ca5354b9b0ff44dd1",
    "upstanding74": "6c7bd92e4abb0fde1d5792432b40b27a0921f39b9eb443b873212fbd4bcaae4e",
    "upstanding75": "7cb66c3eb1a91f9ee5b336007f04011a4351421b48756e84280c22e74d1d547b",
    "upstanding76": "63ce61e55fe4a488778a4c6b3314faa809a83c124eab8f629c14a81e63d40b3b",
    "introspective77": "a8ed04a93b798d46a09e7cef6f25bd35ff8bff93f451bbe415a970e5730e3ebb",
    "introspective78": "555db97545d99c7cf3d8d90f4e868f387a858cad155a56ab0d0a45c393e55fe5",
    "introspective79": "aa93e2c381a8792600f011d08a05811e74cecaafbea658866a0e6e84ca92dc4d",
    "introspective80": "f90296d00de698dd6e3fff6fce9919e94c0518d7e62bf2d4a905036dc48a25a8",
    "introspective82": "19f5542d1ffce941633a13b8336b475ae77a901deda6eee94f7dec420558b533",
    "introspective83": "d1d4ec55540b9db6a44ac6bdb91c0cf750262ce03435dd099f4add8158b98515",
    "neurotic87": "8347d6c91262401e31f5d918d7fbed1c10f0f02fb8daa62ff8d5d9efba8da1a0",
    "neurotic89": "0cffbbc5eae721f5b6211a1a7f63b9a158e449182cfe2028c90d74df608970ee",
    "neurotic90": "2e11bb46e614896f072923bb830bfacb197b4953e114000aeb681d36de1dc828",
    "neurotic91": "7d8c5701c89566825e8a4f92572b653b056dbf5ee2753c382c38305d07401c41",
    "neurotic92": "5d91c0fc0d14fe42953df3f80472f76e19b5d30291de8b8ae99621f30eb376ea",
    "neurotic93": "f5ce422ac294fbbda2ae6fb37e4773894abe5a8c124aacf5d6f17182279b5b86",
    "neurotic95": "1b6dbce25efd41260288eb04b2542e9caedca69f674263644fdf4d93fcc38cac",
    "silly97": "2ef347d562d51132d079ccfad5ab1f7cb4db161428ff8c036054fe2be8342ea4",
    "silly99": "616d4559905e1f979c2d65eaf5f2eb56ba100cb47cbf16d2b8aaa87671f7b450",
    "silly100": "3f7e180210c869ab5e7e01a147a65ab4887add14885ff33ec069b2981eccb02b",
    "silly101": "acd30b16a4c2e3126bc1360264fa6438b4c8bad31070fd4551f55ebc959e809a",
    "silly102": "1dcb73c3b798455ca630e8468a8c1dc5d1e2d1874a7af59045a90a626b0dcd06",
    "stable103": "340d14701de710b1cdb44ca275d96492d8d79c2019bf998bd99ce860fbc129b6",
    "stable104": "fe9d669b95c1e664bc0b46d72afaabb2be337526e2ff5d15bee3ae1f418156b4",
    "stable105": "f4a1c2422b7b84c00ef0de4fe4015c8bab08f930d7cc20b7fc031802f6f949c7",
    "stable106": "950ca858eb60a20bcb2f6b6b0b44947748315c115a4d1930cc3e10003eb1e31b",
    "stable107": "2d11bdc56f5316827393ba12f0f31391803b71c731790638c973be4c13978b1c",
    "sweet109": "85e38f2c40a39c8c7a02ff6512413a95fcbe2903b8d34528e2c9f599d13ac637",
    "sweet110": "79618b94842c3f52d531194735a18e15bde56ac0236c6838106fdbf8bb86312c",
    "sweet111": "eb2dd6f19e639cddb1178bc0912c04d57ea69a2c65ec982c77ece3ec399e4d0c",
    "sweet112": "4926e1b00435dfd66a8a902eef375ec959396ab2407030a3f0ea2b9acf01bc23",
    "unabashed114": "0e6157ab7a37c621f15e61aa05b0edb3896c0c5e38d65fd0d329199da3e32a19",
    "unabashed115": "2513e7e4b64c241bef92020bc8191b089ee8c63fa08a3d4d717d3c650c6c7085",
    "unabashed116": "55eb5ddd248a35331d93d1eb61c0df0db4581ecbdf3a6eaa30aed751748f8e76",
    "unabashed117": "9b659598e655ba172ecb0975153f6fe9b044702daaad1b52f271207959459cca",
    "unabashed118": "7bbbc45331e27c93342ff7015368ff079271099d9ea821aff676fa67daa59f7d",
    "unabashed119": "612c6d519baa1f085885a0edb4ac8eba3ab6991de7cb4b72ee3e6010e4549a9d",
    "unabashed123": "e285a19a2d824a0efc6f1f69f09abb9e6b45f8a340a6ab5b6522ea9c8527604c",
    "unlawful124": "b2843eaf9270080fd507bb8ad1f7d8e48c6a70e78dddc34ffd641d382603e939",
    "unlawful126": "b062a5e8f58b439b3a380786a41bbc5d727609707ecf399fab0589d1b236ce70",
    "unlawful127": "a3ba99f79dd5bb1c780d51e4db417fced0cf0c82429222fc9eaa5bff61662af2",
    "unlawful130": "0b3ff1c321a8665fd6b1dfd56c1980cc5a65c6b3e3fec519e870ba6975864495",
    "unlawful132": "ddf61b47b02b072c296a31be2cd7047dc44b881efb672ac3f0020a20697e1f7d",
    "unlawful133": "d888a939fcfad4a13ed9880e64abff16d5b29aff246c7e74d9d8a70c65a96fc3",
    "unlawful134": "5fb78d04459437b12464dec527eec7c271a9aa2ebc9f97a0364fbd181797d90a",
    "rare135": "4d398ef6b67c7624dfe635c9de8f2710c0e562c640544fc69f75726f90e57a99",
    "rare136": "b6c875ed69717edc5bc98d30f10fe051beebcd5e7a618eede3480f97c17231c6",
    "rare137": "932ed0ffa24998ceb3a0da34f36aadb970512f3820ebed9dc58d3295ed5f3353",
    "rare139": "75eb7bd3e9ac2160095d7c241167c2f2c7ba14eab22b647486ebf3836f739f61",
    "shunned140": "beb8ba3c19ea9540395bc650da8c6a61c4f54168ad8d1c9829f13e93772ce027",
    "shunned142": "78d817b21be4026c95949a9f56a4e8b37bebe7c4291f94c82978cc510019b598",
    "shunned143": "b679acfc632d29f51c8e6efc8adb699068433a593f3681a24783261bbaa47393",
    "shunned144": "cbb84e1af03f7cc67814bcc31eeffb0cba12476b08268c12b06401de5ffc0702",
    "shunned147": "8ee566db0d488e9ae067c46beee2e64e38dc78aa090151d412ce3fe2cbcfc70d",
    "shunned149": "59fab34aff17d524611d7dd8bda9e06e47074a2d7ef52fb429efa8f83aefdefc",
    "shunned150": "c31867c61990df3e44aab1a7c7906b17733e358577a71944d432acac7fdcb71f",
    "shunned152": "cb96fa725aeb43e603993a026abdea15f2b865e0ac0c27035d0ea629991dcd11"
}

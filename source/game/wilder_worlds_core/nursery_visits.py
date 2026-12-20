from .hearing_jurisdiction import current_group, official, shunned
from .kit_care import capable
from .monthly_flavor_resources import fingerprint
from .nursery_camp import (
    CAMP, ORIGINAL as CAMP_ORIGINAL, CARE, HURT, LESSON, PLAY, REBUFF,
    SUPPORT, TEASE, Guest, Visit,
)
from .recovery_moments import contagious, present
from .services import rank


RAIN = {"neurotic92", "brooding48", "general20", "general27", "introspective84", "neurotic94"}


VISITS = {
    **CAMP,
    "general15": Visit(
        "parent",
        "“Make r_c:1 play with me!” you beg r_c:0. “Go on, ask nicely.” "
        "You do. This time r_c:1 says no just as nicely. Somehow that’s worse.",
        "{contact} helped {player} ask to join a game.", LESSON,
        Guest("kit sibling", "{contact} didn’t feel like playing with {player}.", REBUFF),
    ),
    "general17": Visit(
        "parent",
        "“I told you to leave that nest alone!” r_c:0 snaps. Before you can get a word out, "
        "r_c:1 pipes up. “It was me. I wanted the feathers.”",
        "{contact} wrongly blamed {player} for pulling a nest apart.", ({"trust": -1}, {}),
        Guest("sibling", "{contact} owned up before {player} could take the blame.", CARE),
    ),
    "general25": Visit(
        "parent",
        "“I didn’t touch the honey,” you tell r_c:0. “Good. Then you won’t mind lifting "
        "your paw.” You try. A whole clump of moss comes up with it.",
        "{contact} caught {player} with honey on one paw.", ({}, {"trust": -1}),
    ),
    "general26": Visit(
        "parent",
        "You ask r_c:0 if it’ll rain tomorrow. “Why? Have you got somewhere to be?” "
        "You nod. There’s a hole in the nursery roof, and it’s right over your head.",
        "{player} showed {contact} where the rain gets in.", LESSON,
    ),
    "general31": Visit(
        "parent",
        "r_c:1 has taken your warm spot again. You wriggle in between r_c:1 and r_c:0. "
        "A tail settles over both of you. You suppose there’s room.",
        "{contact} tucked {player} in for the night.", CARE,
        Guest("littermate", "{player} and {contact} shared the warmest spot in the nest.", CARE),
    ),
    "assertive34": Visit(
        "parent",
        "You’ve pinned r_c:1! “Let go,” r_c:0 says. Only then do you hear the little squeak "
        "under your paws. You jump back. “Sorry. I thought you were still playing.”",
        "{contact} reminded {player} when to stop a play fight.", LESSON,
        Guest("kit sibling", "{player} played too roughly and hurt {contact}.", ({}, {"comfort": -2})),
    ),
    "assertive35": Visit(
        "parent",
        "r_c:1 bets you can’t yowl any louder. Halfway through proving it, you hear r_c:0 "
        "above you both. “I win. Now go and play outside.”",
        "{player} gave {contact} a headache with a yowling contest.", ({}, {"comfort": -1}),
        Guest("kitten", "{player} and {contact} tried to outyowl each other.", PLAY),
    ),
    "assertive37": Visit(
        "queen",
        "“Follow me,” you whisper to r_c:1. You’re nearly through the brambles when "
        "r_c:0 lifts you by the scruff. From up here you can see all the way to the trees!",
        "{contact} carried {player} back from the camp entrance.", LESSON,
        Guest("kit sibling", "{player} tried to lead {contact} out of camp.", PLAY),
    ),
    "assertive42": Visit(
        "queen",
        "You tell r_c:1 to watch for grown cats while you dig under the camp wall. "
        "“Here’s one,” r_c:1 announces. You look up into the eyes of r_c:0.",
        "{contact} found {player} digging under the camp wall.", ({}, {"trust": -1}),
        Guest("kit sibling", "{contact} kept watch for {player} a little too well.", PLAY),
    ),
    "assertive45": Visit(
        "kit sibling",
        "“They said I run like a frog,” r_c:0 tells you. “Show me.” You try a hop, "
        "then another. By the time you reach the nursery, r_c:0 is hopping too.",
        "{player} cheered {contact} up after the others teased them.", SUPPORT,
    ),
    "brooding53": Visit(
        "parent",
        "You press your face into the fur on r_c:0’s chest. “Too bright?” You nod. "
        "A paw comes to rest over your eyes.",
        "{contact} kept the light out of {player}’s eyes.", CARE,
    ),
    "brooding57": Visit(
        "kit sibling",
        "“They won’t let me play,” r_c:0 mutters. You watch the mossball roll past. "
        "You could steal it. Instead, you roll a better one and nudge it over.",
        "{player} made a mossball for {contact} after the others left them out.", SUPPORT,
    ),
    "introspective81": Visit(
        "parent",
        "“Will its family come looking?” you ask r_c:0. The beetle hasn’t moved since "
        "you stepped on it. “I don’t know, little one. Let’s put it back under the leaf.”",
        "{contact} helped {player} lay a beetle to rest.", CARE,
    ),
    "introspective85": Visit(
        "parent",
        "“What was I doing before I was born?” you ask r_c:0. “Well, you weren’t asking "
        "me questions.” You wait. “I’m still thinking,” comes the sleepy reply.",
        "{player} asked {contact} about life before birth.", LESSON,
    ),
    "introspective86": Visit(
        "sibling",
        "“Do you think StarClan can see us through the roof?” you ask r_c:0. "
        "“I hope so. I’ve been good all day and I haven’t been outside once.”",
        "{player} and {contact} wondered how much StarClan could see.", PLAY,
    ),
    "neurotic88": Visit(
        "parent",
        "“What if I don’t want to sleep in the apprentices’ den?” you whisper to r_c:0. "
        "“Then we’ll pick out the softest moss in camp. You can take a bit of home with you.”",
        "{player} told {contact} about being afraid to leave the nursery.", CARE,
    ),
    "neurotic96": Visit(
        "healer",
        "The medicine den smells so sharp your eyes water. You duck behind r_c:1. "
        "“Just one paw,” r_c:0 promises. You stick it out from behind r_c:1’s tail.",
        "{contact} let {player} hide during a checkup.", LESSON,
        Guest("parent", "{player} hid behind {contact} in the medicine den.", CARE),
    ),
    "silly98": Visit(
        "queen",
        "You and r_c:1 crouch behind a twig and inch toward the camp entrance. "
        "“Funny,” r_c:0 says. “I’ve never seen a branch with eight paws before.”",
        "{contact} spotted {player} trying to sneak out of camp.", PLAY,
        Guest("kit sibling", "{player} and {contact} tried to pass for a branch.", PLAY),
    ),
    "sweet113": Visit(
        "parent",
        "You’re still sniffling over the beetle you stepped on when r_c:0 brings you a "
        "tiny flower. The stem’s too long, but the blossom covers it perfectly.",
        "{contact} brought {player} a flower for a little beetle’s grave.", CARE,
    ),
    "unabashed120": Visit(
        "kit sibling",
        "“They laughed at my hunting crouch,” r_c:0 whispers. "
        "“Like this?” You creep forward with your rump in the air and trip over your own "
        "paws. Soon you’re both doing it.",
        "{player} made {contact} laugh after a bad first try at stalking.", SUPPORT,
    ),
    "unabashed121": Visit(
        "kitten",
        "You lick the last scraps off your whiskers. “Where’s my mouse?” r_c:0 asks. "
        "“I left it right here,” r_c:1 says. Your ears go hot. “I thought you meant it for me.”",
        "{player} ate the mouse meant for {contact}.", ({}, {"like": -1}),
        Guest("parent", "{player} admitted eating the wrong mouse to {contact}.", ({}, {"trust": 1})),
    ),
    "unabashed122": Visit(
        "parent",
        "“Hold still.” r_c:0 licks dirt off your forehead. “How did you manage to "
        "land on your head?” You’d rather like to know that yourself.",
        "{contact} groomed {player} after a tumble.", CARE,
    ),
    "unlawful125": Visit(
        "queen",
        "You squeeze through the first layer of brambles. “All clear?” you whisper back "
        "to r_c:1. “No,” answers r_c:0. You back out again.",
        "{contact} stopped {player} from slipping out of camp.", ({}, {"trust": -1}),
        Guest("kit sibling", "{player} and {contact} tried to sneak through the brambles.", PLAY),
    ),
    "unlawful128": Visit(
        "parent",
        "“Are you listening?” r_c:0 asks. You nod. “Then what did I just say?” "
        "You wish you’d started listening a heartbeat sooner.",
        "{contact} caught {player} daydreaming through a scolding.", ({}, {"respect": -1}),
    ),
    "unlawful129": Visit(
        "parent",
        "You teach r_c:1 the best word you’ve ever heard. Of course, the moment r_c:0 "
        "comes in, r_c:1 tries it out. “Who taught you that?” r_c:1 points a paw at you.",
        "{contact} found out where {player}’s sibling learned a rude word.", ({}, {"trust": -1}),
        Guest("kit sibling", "{player} taught {contact} a very rude word.", PLAY),
    ),
    "general5": Visit(
        "kitten",
        "r_c:0 bats the mossball straight at you. You duck. It bounces off your back "
        "and rolls between the two pebbles. “That counts!” you squeak. “I won!”",
        "{player} beat {contact} at mossball with a lucky bounce.", PLAY,
    ),
    "general6": Visit(
        "kitten",
        "You’ve got the mossball pinned under both paws. At least, you thought you did. "
        "r_c:0 is already halfway across the nursery with it. “Hey! Best two out of three!”",
        "{player} lost a game of mossball to {contact} and asked for another round.", PLAY,
    ),
    "general8": Visit(
        "apprentice",
        "“Go on. See if you can hear me coming.” You squeeze your eyes shut. "
        "Something tickles your nose. How did r_c:0 get that close?",
        "{contact} showed {player} how quietly an apprentice can creep up on prey.", LESSON,
    ),
    "general9": Visit(
        "apprentice",
        "“Want to come hunting?” You scramble to your paws. r_c:0 snickers. "
        "“Oh, I forgot. You’re still a kit.” You wish you hadn’t looked so eager.",
        "{contact} teased {player} about being too young to hunt.", TEASE,
    ),
    "general10": Visit(
        "warrior",
        "You’ve barely poked your head into the warriors’ den when a tail sweeps you back out. "
        "“Try again when you’ve got your warrior name,” r_c:0 murmurs.",
        "{contact} turned {player} away from the warriors’ den.", REBUFF,
    ),
    "general12": Visit(
        "kitten",
        "“Pass it here!” You wave both paws. r_c:0 looks right at you, "
        "then bats the mossball the other way.",
        "{contact} left {player} out of a game of mossball.", REBUFF,
    ),
    "general14": Visit(
        "littermate",
        "You and r_c:0 whisper warrior names to each other until you’re both yawning. "
        "You’ve decided on matching ones. Now you just have to tell the leader.",
        "{player} and {contact} picked out matching warrior names.", PLAY,
    ),
    "general16": Visit(
        "sibling",
        "You wake with a paw in your face. It belongs to r_c:0. "
        "You tuck your nose under it and drift off again.",
        "{player} and {contact} curled up for a nap together.", CARE,
    ),
    "general19": Visit(
        "apprentice",
        "“Don’t let it touch the ground!” r_c:0 flicks a leaf into the air. "
        "You leap, miss, and catch it on the tip of your ear.",
        "{contact} taught {player} a game with a falling leaf.", PLAY,
    ),
    "general20": Visit(
        "queen",
        "Every pawprint you leave fills up with rain. You’re halfway into the nursery "
        "when r_c:0 looks down at your muddy paws. “Oh, no. I just changed that moss.”",
        "{player} tracked mud across the bedding {contact} had just changed.", ({}, {"comfort": -1}),
    ),
    "general22": Visit(
        "warrior",
        "It was much easier climbing up the side of the nursery than it is getting down. "
        "“Back paws first,” r_c:0 calls softly. “Here, put one on my shoulder.”",
        "{contact} helped {player} climb down from the nursery wall.", CARE,
    ),
    "general24": Visit(
        "parent",
        "You tug on r_c:0’s ear. Nothing. You lean in to try a little yowl. "
        "“Got you!” A paw scoops you in against warm fur. You squeal for another turn.",
        "{contact} pretended to be asleep until {player} came within reach.", PLAY,
    ),
    "general27": Visit(
        "leader",
        "Rain drips off your whiskers. Then it stops, though you can still hear it "
        "pattering all around you. You look up. r_c:0 is standing over you, getting soaked.",
        "{contact} sheltered {player} from the rain.", CARE,
    ),
    "general28": Visit(
        "queen",
        "You stumble and land hard on one paw. “Let me see,” r_c:0 murmurs. "
        "By the time you’ve explained just how far you fell, it hardly hurts at all.",
        "{contact} comforted {player} after a tumble.", CARE,
    ),
    "general30": Visit(
        "littermate",
        "A noise outside makes r_c:0 stir. “It’s all right,” you whisper, "
        "pressing close. “I’m keeping watch.” You last three whole heartbeats.",
        "{player} tried to keep watch while {contact} slept.", CARE,
    ),
    "assertive39": Visit(
        "warrior",
        "“Show me a battle move!” r_c:0 taps your nose. You swat back and miss. "
        "“First lesson. Watch my shoulders, not my paws.” This time you duck.",
        "{contact} taught {player} how to spot a swipe coming.", LESSON,
    ),
    "cool61": Visit(
        "leader",
        "You’ve made up a song about the Clan leader. Halfway through the bit about "
        "the enormous paws, you spot r_c:0 listening. “Well? How does it end?”",
        "{player} sang a song about {contact} within earshot of the leader.", PLAY,
    ),
    "upstanding69": Visit(
        "deputy",
        "“What if a butterfly flies right out of camp?” r_c:0 asks you in the nursery. "
        "“I let it go!” you say. “Good. And if it’s a really big butterfly?” You have to think about that one.",
        "{contact} helped {player} work out when to stop chasing a butterfly.", LESSON,
    ),
    "introspective84": Visit(
        "parent",
        "“Where does the rain come from?” you ask r_c:0. “The clouds.” "
        "“And where do they get it?” This time the answer takes a lot longer.",
        "{player} asked {contact} where clouds get their rain.", LESSON,
    ),
    "neurotic94": Visit(
        "sibling",
        "You don’t want to go out in the rain. Then r_c:0 jumps in a puddle, "
        "and the splash reaches you all the way inside the nursery. You jump in too.",
        "{contact} coaxed {player} outside to play in the rain.", PLAY,
    ),
    "unlawful131": Visit(
        "warrior",
        "You pounce on r_c:0. “Help! I’m pinned!” You plant a paw on the warrior’s chest. "
        "You’d have won even if r_c:0 hadn’t rolled over first.",
        "{contact} let {player} win a play fight.", PLAY,
    ),
    "shunned141": Visit(
        "queen",
        "“Just one game?” You roll a mossball over to r_c:0. "
        "“Quiet. You’ll wake the little ones.” The ball lies between you until you take it back.",
        "{contact} turned down a game with {player}.", REBUFF,
    ),
    "shunned145": Visit(
        "queen",
        "You try to settle beside r_c:0. Before your pelts can touch, "
        "a tail curls across the empty patch of moss. You find somewhere else to sleep.",
        "{contact} left no room for {player} in the nest.", REBUFF,
    ),
    "shunned146": Visit(
        "medicine cat",
        "“Open wide.” You stick out your tongue for r_c:0 and cross your eyes for good measure. "
        "“That’s all. You can go.” You’d hoped for a laugh.",
        "{contact} barely spoke to {player} during a checkup.", REBUFF,
    ),
    "shunned148": Visit(
        "leader",
        "You catch r_c:0’s eye and lift your tail in greeting. "
        "The Clan leader looks away. Slowly, you lower it again.",
        "{contact} ignored {player}’s greeting.", REBUFF,
    ),
    "shunned151": Visit(
        "leader",
        "“I haven’t decided about the ceremony yet.” You stop short at the sound of "
        "r_c:0’s voice. Then you hear your name. Are you going to be left in the nursery?",
        "", ({}, {}),
    ),
}


ORIGINAL = {
    **CAMP_ORIGINAL,
    "general15": "395b6511e24cee19792bc2d0b3f33be034a4a2c56b41996fcdb88bcf682794b3",
    "general17": "b3098751a9cb15f6e9a8325bdf7362d7e7190da70e3d4e4f33d7eecb145d1999",
    "general25": "a6e29562b31a49f3df73ad56bc4b25bc4fef5593de525f416b950506fa2c0397",
    "general26": "d36ba8ce70fd8dbf43b2b55839a9aa195c6fe855ffb26e978b93d0b7f7d86cbc",
    "general31": "38f09999b71cc377f14fd7fe5968377a65a55229a2f84494d6a45c8d6e54c02e",
    "assertive34": "3a0c49cb3e3ab38c4ca6072398bd0a483e18042051aec1d37e2f468645972834",
    "assertive35": "a1c7d0931040fbd0a3e082c9820ebeadd99f06172f65ba19bc330b04a5af54d2",
    "assertive37": "0ffc683c8782dcc64c371fc701a9c30cb2bf22c91784aa66e6030b0ad5ee1da4",
    "assertive42": "0ffc683c8782dcc64c371fc701a9c30cb2bf22c91784aa66e6030b0ad5ee1da4",
    "assertive45": "da2f1ca890c0c39768d21f97eda9a1a5a4e0574823a174b151545d964fa9827b",
    "brooding53": "bf5f94ff41fe9ac93dcfea0844d013ed3c25b62c0a11ddcf83b5023e622200b3",
    "brooding57": "95df713adc42c3628da9778f4ec613232bcc3492160e6e25f765926f60356ecd",
    "introspective81": "ad6962c11a643a54e233b29c4708d6a8dee0a0f60a241f5ec0a622a3fe943cf3",
    "introspective85": "d7c1322ff0510ecca419790e266ece23cec3fd69f3dbc0db97acd90e513e9a33",
    "introspective86": "63eca72f1aa3b6e6ba2c001ae091a4b0c9cec38e697f32b152940529b0fc0100",
    "neurotic88": "556a5a110bf02d4f8031b8615ccfbc5c2cd86b6ed29e8f8219128fefb842bd05",
    "neurotic96": "6f14d2c82f03a14a8653b378c32dd5d59f424c835f1036710f6c0f8ce9e96f22",
    "silly98": "10c6343175faaca8187b5b719eec7f42156de8c420ef4d4840ac158b897ae626",
    "sweet113": "5545106a9e85b4a5fac2e41ad04db01d1659d263ff32f26fd6e0dd50bb007930",
    "unabashed120": "80ba9493b2c7fecdd2a84f9a12ce6d32a78e2259e20e8f58016107748aa16a14",
    "unabashed121": "cb5ec93f255c6db70cbe33927b82048f56c55cbdedced6d429fe1a44f8a5cb6c",
    "unabashed122": "94ea8adabded63651429d8e1e6b9b202503eb6a5d01d545a2aaa517d2961c16a",
    "unlawful125": "b4d5276791813e2586632bdd715a7e64d7534d50778cd72a49196ab2ce998fb6",
    "unlawful128": "26470a0de8ec108a82b45d6c0dd69cb9dfe793a3756162e4f099ee649883512e",
    "unlawful129": "90215c5b1aec8a485fe1061c0a744b6410efce060c878c75a38fa24ea7bbd07a",
    "general5": "aa1f698a993f7e6caba6b1170fa2d35d18f88983a8d9b27a3341bff9dfe3c7d2",
    "general6": "55ee53fc45d79f9ee5e0c5657d1ea92ac1b23d3e4250089467fd1b28e619db90",
    "general8": "30cb0fd8fa954330874b1264bc075d96745616caa8037ec4f7e771110fedd2d6",
    "general9": "2c1f739ee08db30a654efe50ed9bb849e40ae90d9c99fee52c22b5a3dc6fe500",
    "general10": "e1fe7b117f123f67be74726412433133b67fc4f9f4a8aa0ac6c4c1f85b0a5bb0",
    "general12": "45dfc3bf54d13f8ce47454718afe1bc7bc92843794d392d86901189a234e34c0",
    "general14": "99a627a862d2788d5f64bd14bd31d9e56db082a39d99ba9eaad069b84f20717d",
    "general16": "4a21dc1e2e6dd0d5cfa8ada31dc57e251f7ae7e1b094f84c2a214dce9e2daf74",
    "general19": "1579a6a8ee80ac85902247a44ae1fe6310480fa07a2da6005d5b88a48689f243",
    "general20": "9597551e1efac0f1d14946b97c96ab873c7f041c7df042a2e1288e4a4f36dda2",
    "general22": "53cc5aa8783a6dc850ac4dfbc60983f39da16470a2e0e26e8a29f5a12a3d2a48",
    "general24": "3f212d4f0cf391854229778c6476332ffc882762fc9400e4cbf4e01990a241bf",
    "general27": "ddd11da48c135c9811be3bfe1f4e201a4b653010ac3764361d4285f7c425e0c4",
    "general28": "621e835efcc931c976a64fb8ce8a029694e6887ed7eca67f713483443ebc6f52",
    "general30": "c39b336e1f36f4e7465356e7fb48c77096108537145a1ef655b0fcb34ab450be",
    "assertive39": "9bfea03184073089304e12792a40cba6bcfe5c33e7c23387f3e7d38bd37d7b07",
    "cool61": "446eaa12ff78cbbaae269b24b0f70bdb52fc69c91f151c8ef089624ad2779407",
    "upstanding69": "acb6a939d8ad21b4a3444444d873f8f37dac4e351b58bf5ff75cfbe4f94564ba",
    "introspective84": "77218d268411249346a7cfa17ae5098236fa327a9e123d70d1f3064dd9db40b6",
    "neurotic94": "5809896bce3deebe86d8d1aed6587ce789c174775873c81e945d6c9781705ba5",
    "unlawful131": "229a683a0b98c46c919d26cc335ed790f0a6d126d7b9ec87f84f18d59dd50204",
    "shunned141": "f233d08680f84d1b1826a31e28184d6228a72551d40e92df79060bbff094e312",
    "shunned145": "e11b5cda8f12ff21dc1213385f460739eac402facffbabfbc117ff2ff6a714c3",
    "shunned146": "33f0fe83235e5ad7f1f6f9f7bc23ca7fbc54e6b59849e3af78842ba0a3acaf99",
    "shunned148": "a9f62079f934d2f5fee529e96b7c4c0f09dbfd8be5ab2b762467f40ab99ff6e7",
    "shunned151": "7b1c7782a3f9bd71f7334822669fe79baf96e0789cf1ad652a62a0ad5db6248a",
}


def scene(key, event, directory, player):
    if (key in VISITS and directory == "events/lifegen_events/moon_events/living/"
            and rank(player) == "kitten" and fingerprint(event) == ORIGINAL[key]):
        return VISITS[key]
    return None


def _here(cat, owner, game):
    return (present(cat, owner, game) and not getattr(cat, "example", False)
            and capable(cat) and not (cat.illnesses and contagious(cat)))


def _suitable(cat, player, role, group, owner, game):
    if (cat is player or current_group(cat, game.clan) != group
            or shunned(cat, group) or not _here(cat, owner, game)):
        return False
    if role in ("parent", "sibling", "littermate"):
        if role == "parent":
            return cat.moons >= 12
        if role == "littermate":
            return cat.moons == player.moons and rank(cat) == "kitten"
        return cat.moons >= 1
    if role == "older":
        return cat.moons >= 6
    if role == "playmate":
        return (rank(cat) == "kitten" and 1 <= cat.moons < 6
                or rank(cat) == "apprentice" and cat.moons >= 6)
    if role in ("kit sibling", "kitten"):
        return rank(cat) == "kitten" and 1 <= cat.moons < 6
    if role == "healer":
        return rank(cat) in ("medicine cat", "medicine cat apprentice") and cat.moons >= 6
    if rank(cat) != role:
        return False
    if role in ("leader", "deputy") and official(owner, game.clan, group, role) is not cat:
        return False
    return cat.moons >= (1 if role == "kitten" else 6 if role == "apprentice" else 12)


def candidates(key, visit, owner, game):
    if visit is None:
        return None
    player = game.clan.your_cat
    group = current_group(player, game.clan)

    def eligible(cat, part=visit):
        from dialogue.voices import disposition

        if part.role == "parent" and cat.ID not in (
                player.parent1, player.parent2, *player.adoptive_parents):
            return False
        if not _suitable(cat, player, part.role, group, owner, game):
            return False
        if key == "brooding54" and cat.moons >= player.moons:
            return False
        if not part.log and not key.startswith("shunned") and key != "cool62":
            return True
        feelings = cat.relationships.get(player.ID)
        if key.startswith("shunned") or part.effects in (TEASE, REBUFF, HURT):
            return feelings is None or (feelings.like < 40 and feelings.comfort < 40)
        stances = {disposition(cat, player), disposition(player, cat)}
        if "hostile" in stances:
            return False
        if key in ("general14", "general16", "general17", "general24"):
            return True
        if part.effects in (CARE, SUPPORT, PLAY) or key in ("introspective81", "introspective85"):
            return "guarded" not in stances
        return True

    def allowed(cat, alias="r_c:0"):
        if alias == "r_c:0":
            return eligible(cat)
        if alias == "r_c:1" and visit.guest is not None:
            return eligible(cat, visit.guest)
        if alias == "r_c:2" and visit.third is not None:
            return eligible(cat, visit.third)
        return True

    return allowed


def cast(key, visit, chosen, owner, game, choose):
    from .weekly_weather import current

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if (group is None or not 1 <= player.moons < 6 or not _here(player, owner, game)
            or chosen.get("y_c") is not player):
        return None
    if key in RAIN and (current(game, group) or {}).get("kind") != "rain":
        return None
    if key.startswith("shunned") and not shunned(player, group):
        return None
    if key == "shunned151" and player.moons != 5:
        return None

    if key == "introspective79" and (current(game, group) or {}).get("kind") != "cloud":
        return None
    if key in ("neurotic88", "stable106") and player.moons < 4:
        return None

    if not visit.role:
        return {"y_c": player}
    eligible = candidates(key, visit, owner, game)

    contact = chosen.get("r_c:0")
    if contact is not None:
        if not eligible(contact):
            return None
    elif visit.role in ("parent", "sibling", "kit sibling", "littermate", "healer"):
        return None
    elif visit.role in ("leader", "deputy"):
        contact = official(owner, game.clan, group, visit.role)
        if contact is None or not eligible(contact):
            return None
    else:
        pool = [cat for cat in owner.all_cats.values() if eligible(cat)]
        if not pool:
            return None
        contact = choose(pool)
    cast_ids = {player.ID, contact.ID}
    result = {**chosen, "r_c:0": contact}
    for alias, part in (("r_c:1", visit.guest), ("r_c:2", visit.third)):
        if part is None:
            continue
        guest = chosen.get(alias)
        if guest is None and alias == "r_c:1" and key in ("cool65", "silly102", "unlawful127"):
            pool = [cat for cat in owner.all_cats.values()
                    if cat.ID not in cast_ids and eligible(cat, alias)]
            if pool:
                guest = choose(pool)
        if guest is None or guest.ID in cast_ids or not eligible(guest, alias):
            return None
        result[alias] = guest
        cast_ids.add(guest.ID)
    return result


def interaction(key, visit, chosen):
    from dialogue.voices import disposition, temperament, upbringing

    if not visit.role:
        return visit.text, []
    player, other = chosen["y_c"], chosen["r_c:0"]
    text = visit.text
    if key == "general4" and temperament(chosen["r_c:1"]) == "blunt":
        text = ("At a nod from r_c:0 you spring together. “Claws in!” r_c:1 lifts a paw. "
                "You let go. “How do you expect me to carry you both all the way to the nursery?”")
    elif key == "general11" and disposition(other, player) in ("close", "devoted"):
        text = ("“I wonder where you could be,” r_c:0 says for the third time. "
                "A tail tickles your nose. You both burst out laughing.")
    elif key == "brooding49" and disposition(other, player) in ("close", "devoted"):
        text = ("“Want me to go?” asks r_c:0. You shake your head. "
                "For a long time you sit together without saying another word.")
        visit = visit._replace(log="{contact} kept {player} company in a quiet spot.")
    elif key == "introspective80" and disposition(other, player) not in ("close", "devoted"):
        text = ("“Were you ever scared on patrol?” you ask r_c:0. "
                "“You should see how far a warrior can jump when a frog croaks underfoot.”")
        visit = visit._replace(log="{player} asked {contact} about getting scared on patrol.")
    elif key == "stable107" and upbringing(other) == "kittypet":
        text = ("“Step like you’re sneaking past a sleeping dog,” r_c:0 tells you. "
                "“In my old house, one creak and the barking started.” You try again, paw by paw.")
    elif key == "silly101" and upbringing(other) == "kittypet":
        text = ("“What does a mediator do?” you ask r_c:0. “Say two cats want the same "
                "cushion.” “What’s a cushion?” “Oh, right. Say two cats want the same nest.”")
        visit = visit._replace(log="{contact} tried to explain cushions and mediation to {player}.")
    wary = "guarded" in (disposition(player, other), disposition(other, player))
    if wary and key in ("general14", "general16", "general24"):
        if key == "general14":
            text = ("“If my warrior name ends in ‘claw,’ will you ask for ‘fang’?” "
                    "you ask r_c:0. There’s a long pause. “Only if I get to be ‘claw.’” "
                    "You can live with that.")
            log = "{player} and {contact} bargained over their warrior names."
        elif key == "general16":
            text = ("There’s only one dry patch of moss left and r_c:0 is lying on it. "
                    "You start to turn away. A paw pushes half the moss toward you.")
            log = "{contact} shared a little dry moss with {player}."
        else:
            text = ("You almost tug on r_c:0’s ear, then think better of it. "
                    "“Are you awake?” One eye opens. “I am now. What is it?” "
                    "You sit down a tail-length away and start to explain.")
            log = "{player} woke {contact} for a quiet talk."
        step = {"comfort": 1, "trust": 1}
        visit = visit._replace(log=log, effects=(step, step))
    elif key == "neurotic88":
        if disposition(other, player) in ("close", "devoted"):
            text = ("“It’s silly. I’m going to miss hearing you snore.” You feel r_c:0 "
                    "start to purr. “You’ll hear me all the way across camp. I promise.”")
        elif upbringing(other) == "kittypet":
            text = ("“Will I miss my nest?” you ask r_c:0. “I missed my blanket for ages "
                    "when I came here. I still knead the moss till it feels just like it.”")
        elif temperament(other) == "blunt":
            text = ("“What if I’m scared my first night?” you ask r_c:0. "
                    "“Wake me up. I’ll walk you back. Twice if I have to.”")
    elif key == "introspective85":
        if upbringing(other) == "kittypet":
            text = ("“What was I doing before I was born?” you ask r_c:0. "
                    "“My housefolk used to say kittens came in boxes.” You sit up. “What’s a box?”")
        elif temperament(other) == "quiet":
            text = ("“Where was I before I was born?” you ask r_c:0. For a while you think "
                    "you’ve asked too softly. Then a whisker brushes yours. “I wonder that too.”")
    elif key == "general26" and upbringing(other) == "kittypet":
        text = ("“If it rains tomorrow, can we go and sleep in a house?” you ask r_c:0. "
                "“You’d have to persuade my old housefolk to let the whole Clan in.”")
    pairs = [(visit, player, other)] if visit.log else []
    for alias, part in (("r_c:1", visit.guest), ("r_c:2", visit.third)):
        if part is not None and part.log:
            pairs.append((part, player, chosen[alias]))
    return text, pairs

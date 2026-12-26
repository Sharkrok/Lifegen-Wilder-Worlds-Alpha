"""English second-person events shown to the player in the weekly feed."""

from functools import lru_cache
from hashlib import sha256


@lru_cache(maxsize=512)
def wording(key, line):
    # Only change the displayed words. Scheduling and follow-ups use the original event.
    if key not in STORIES:
        return line
    return STORIES[key].get(sha256(line.encode("utf-8")).hexdigest(), line)


STORIES = {
    "general1": {
        # elder
        "9786cb060c0d2cfe4d3dcd5da6dd131a1d6618055062a797ba8a5b9ec186916d": (
            "The kits have taken over your favorite patch of sun. By the time a queen calls them away, you’ve decided you’d rather watch them play."
        ),
        # medicine cat apprentice
        "87518ef7d0303ea458a768dde02950235fac9694212676d61cf93125d09dda04": (
            "r_c:0 drops in to hear what you’ve learned. You’re halfway through showing your sibling how to roll a cobweb when the two of you get stuck together."
        ),
    },
    "general2": {
        # elder
        "099f2f237c82d6aface28169720ed7f617b53aaef2259547a6d315bf7d9b402f": (
            "You wake long enough to roll over and let the sun warm your other side."
        ),
        # medicine cat apprentice
        "c86fec0d88a0712f64a46f2db06f8e7401cb407138f8a1b8880b9bd1f9ae4439": (
            "You’re sure r_c:0 was limping on the other paw a moment ago. You make room beside you anyway. It’s been ages since you had your sibling to yourself."
        ),
    },
    "general3": {
        # elder
        "06489e75236e1fe5afdf9a70054edfc1eed7b4c173c92c173466b5237f8e2153": (
            "You remember when you knew every pawstep in camp. These days you sometimes have to look up."
        ),
        # medicine cat apprentice
        "40723c5f61ab322012a495960765add60f656043aedf9c8ecb84be0179748c7b": (
            "r_c:0’s dreadful cough clears up the moment you mention a bitter mouthful of herbs. You send the kit back to the nursery with a flick of your tail."
        ),
    },
    "general4": {
        # elder
        "96689327c84216258612b7356cedcd1991a88310841112e8979c474f1e3ce97a": (
            "For a little while you miss being small enough to bury yourself in the soft moss at the bottom of a nursery nest."
        ),
        # deputy
        "d3dba88a41f6a305685ee3362e96b883ed38fadb648e1d16ebeac1a3d398fbf9": (
            "You set out alone. At the first fork in the trail you nearly turn to count the cats behind you."
        ),
        # medicine cat apprentice
        "752c0101bcbdc2034b4fac4e718643655708f6a815ff6846e7bec5ea00f647ba": (
            "You’re only a few leaves into your tour of the herb store when r_c:0 asks if there’s going to be a test."
        ),
    },
    "general5": {
        # elder
        "017c5a4287e1838f6a673ee45996a2aa57fd36240a367e35904017175fc2a5c9": (
            "Halfway through your story, a warrior guesses how it ends. You change the ending."
        ),
        # deputy
        "52ddc5fbff49c3c545c04d7efc809f452571fc1a90c60378c401a6d390fa9dbb": (
            "A flick of r_c:0’s tail draws you into the leader’s den. You wait until the pawsteps outside have faded before asking what’s wrong."
        ),
        # medicine cat apprentice
        "ca3fee98ba2ea20dffc22cbd9f9f589cbef04c2e6e825106014d293125735e64": (
            "You and r_c:0 agree to meet after training. Whoever finishes first has to save the other a warm spot."
        ),
    },
    "general6": {
        # elder
        "758a8f04a3dc3624b319ca3b0806c4c5b7207abeb4d797c399f0dff0b11900ea": (
            "An apprentice stops to ask about your first day of training. By the time you finish, someone’s calling for the moss the apprentice was supposed to fetch."
        ),
        # medicine cat apprentice
        "1d568078d0bc1243b86796c7d34fe5ee6a84309b69b5332473f48b90f4c56344": (
            "You clear out a corner of the herb store even your mentor had given up on. There’s room for a whole extra bundle now."
        ),
    },
    "general7": {
        # elder
        "c98c16db39a68b07538bddb083db60ab75d26ac9bd3cffe1ae96f715017f1b80": (
            "First r_c:0 curls up beside you in the sunshine. Then another kit squeezes in. Soon you can’t move a whisker without waking someone."
        ),
        # medicine cat apprentice
        "6d987090da9518c11002c783eb54c20993813354f8f5ddcca80d9c0d08026002": (
            "The warrior apprentices double over laughing at a single word. You laugh a moment too late and hope no one notices."
        ),
    },
    "general8": {
        # elder
        "edf0325e38715379a540314507efa3920ac767024087fc728dfaf723ddb4e6d4": (
            "r_c:1 asks you to tell the kits a story. When the little ones fall asleep, you fall silent. “Well?” whispers r_c:0 from the entrance. “Did you catch it?”"
        ),
        # medicine cat apprentice
        "b379e3cbb3e19a1bb34db2ef8535669154d0ca892bc136a0a2ac50fac7f862b6": (
            "“Who needs checking first?” you ask. “You tell me,” says r_c:0, stepping aside to let you lead the way."
        ),
    },
    "general9": {
        # elder
        "4517195204f77fcf87163112254358fceae60c015ad497c57cee51e4b9c7ea85": (
            "You and r_c:0 share tongues in the clearing. Between the two of you, you piece together a particularly good bit of gossip."
        ),
        # deputy
        "e64d986a17bdfb7fcd22b9619fa1437f69a0bdbd03444cd163b328e0d4f9f8cc": (
            "r_c:0 needs company on a trip out of camp. You spot r_c:1 finishing a meal and ask if there’s room for one more task before a nap."
        ),
        # medicine cat apprentice
        "94df65cd6894004daa9c9feaeb7ca53d9d5ae9291bbc7ed71f59bcc447699ea4": (
            "Three bundles later, you still haven’t found the one you wanted. How does r_c:0 find anything in here?"
        ),
    },
    "general10": {
        # elder
        "3311307c5de4ffda7edd59a71e65417d3869645dd9be291a70a5c7eef6ec312c": (
            "You feel the storm in your joints before you hear the thunder. By the time the rain starts, r_c:0 is beside you with a leaf full of honey-sweet herbs."
        ),
        # deputy
        "066474459a543db37919f877bbbe90d9ef1955d39807e1cfdef324d598406170": (
            "When r_c:0 asks who ought to mentor r_c:1, you suggest watching the kit play. It won’t take long to see who can keep up."
        ),
        # medicine cat apprentice
        "b96a48163c859c652d39c0ec6b2530659ac141a018a16b291522dc6e3fe88895": (
            "r_c:0 promises you’ll get used to the taste. You’d find that easier to believe if your mentor could stop laughing."
        ),
    },
    "general11": {
        # elder
        "b05eaac82c7380dba6bf2d5d0d0eba31b54040149966b53d45ba1b7dbadd0a66": (
            "You stretch out in the sun and count the leaf-bares you’ve seen. Halfway through, you decide you’d rather count the warm days still to come."
        ),
        # deputy
        "9bc8c31f94964cc8595ac13d7b2e6171d00ffad640b8686f1e02596c9cac3fa2": (
            "While the kits sleep, you help r_c:0 patch a drafty spot in the nursery wall. Neither of you dares pull out the last twig. It creaks."
        ),
    },
    "assertive12": {
        # elder
        "b7f9311b5feb2f7371045207df9628969b69bb9d853c426859052d734b80b898": (
            "“Where are you off to?” asks r_c:0. “That’s my business,” you reply. As you pad out of camp, an amused voice calls after you to stay out of trouble."
        ),
    },
    "assertive13": {
        # elder
        "4ab8d721b4576e14d53e7a8ef4dda0e50b9497704dc1395fe3d6337035688f70": (
            "When r_c:0 treads on your leg, you invent a new game. Whoever can creep past the elders’ den without waking you wins."
        ),
        # medicine cat apprentice
        "550a292cb0dc4685489916d3d323500a3288e59df9006f89e69d83fbcf753b88": (
            "r_c:0 insists there’s no need for you to check those stiff joints. You settle in the elder’s path. “Then this won’t take long.”"
        ),
    },
    "assertive14": {
        # elder
        "d4959641f7d08d364fad57fb7abc522ffdffd0d84f7e9a5772ac7ee89812bb36": (
            "The sun slips behind a cloud. You point out to r_c:0 that the leader has a whole den to sleep in, while there’s only one warm rock. A long sigh, and the rock is yours."
        ),
        # medicine cat apprentice
        "73b9a7b3f180521197b8d096aff2eaedf4497c346636008ab9690c5ee32edeea": (
            "You’ve already asked r_c:0 twice about the berries. With a whole Clan depending on you to know the difference, you ask again."
        ),
    },
    "assertive15": {
        # elder
        "33cd912db5a846d852202c9eec09a60d13d184c437f7acb0e7059d1d7f86cc25": (
            "r_c:0 asks when you first felt sure of yourself. You’re still going through the finer points of your apprenticeship when the mediator makes an excuse to leave."
        ),
    },
    "assertive16": {
        # elder
        "185794a279c955335539bd34ac07479c141b2822413d1fbff86de166f9b94032": (
            "r_c:0 warns you that it’s dangerous to go out alone. You thank {PRONOUN/r_c:0/object} for the news. You’ve only been walking these paths for most of your life."
        ),
    },
    "assertive17": {
        # elder
        "872d67826cc4c5114e0512d3b355d96255cc7667a7307d4d24c325dfc86ea2ba": (
            "You catch r_c:1 complaining about how often you wander off. Despite a frantic nudge from r_c:2, the apprentice keeps going. You head straight for r_c:0 to recommend a little extra den duty."
        ),
    },
    "introspective18": {
        # elder
        "9bdf77a35d98da25df05e7359b75115e23745c04942c22115e169fb4725e2520": (
            "An apprentice darts across camp. For a heartbeat, the set of those ears brings back a face you haven’t seen in moons."
        ),
    },
    "introspective19": {
        # elder
        "bb247dfb3a266ee2164917feaf056529ea17898f0b2606dba2be1f04764ce286": (
            "A foolish thing you said as an apprentice comes back to you in the middle of a meal. Surely no one else remembers it. You hope."
        ),
    },
    "introspective20": {
        # elder
        "339395570894cacc5d71f87a2c50a4aa711d4d4d28dad52a08e0f1281cdb36e8": (
            "You turn down a game with r_c:0. Your legs ache too much to chase a moss ball, but the sight of that drooping tail hurts nearly as much."
        ),
    },
    "stable21": {
        # elder
        "6da693ddb89a53c8b6f231157a82a273c2e4874542d8493aaebe78d56d75aa2c": (
            "The first breath of cool morning air feels so good you take another, just as deep."
        ),
    },
    "stable22": {
        # elder
        "2c87e133fc0a284f4155ab0a6c8082de7c4627232ef2b5f953ec64a2ae58ad98": (
            "You ask r_c:0 why you’re still here when so many cats you grew up with died young. “Tell me about one of them,” the mediator murmurs. By sundown you’ve told a dozen stories."
        ),
    },
    "stable23": {
        # elder
        "e3cca48ac68197805297996595fc175e00364eccb57a7f67d8ace88afa3111b8": (
            "A warrior rolls both eyes as you begin your favorite tale about loyalty. You’ve hardly reached the first bend in the trail before half the den is finishing your sentences."
        ),
    },
    "stable24": {
        # elder
        "84b9a0332862d04658978ca13e6118b5f0aa9878939167dcffdfc74cd74cdaf9": (
            "The kits have decided your tail is a snake. You wait until the bravest one is almost close enough to pounce, then hiss."
        ),
        # deputy
        "deb4bc6ed3ce50c6e247c43f7412316aa1531ab9f8417a309119b49b40307609": (
            "For the first time, you let yourself wonder if someone else could do more for c_n in your place."
        ),
    },
    "stable25": {
        # elder
        "c617b7102aea0486800607c2d6530a56e9898bf240a71f5615cce73916752339": (
            "r_c:0 asks how your day’s been while checking your joints. By the time you finish answering, you’ve nearly forgotten why {PRONOUN/r_c:0/subject} came."
        ),
        # deputy
        "82f0e00e7e57d0f0459f792df5a128334ffad8b699a49b84369a9358ed6e830e": (
            "You spend the morning going over a difficult decision with r_c:0. It’s a relief to say everything aloud before you have to face the Clan."
        ),
    },
    "stable26": {
        # elder
        "9e733a8fa79bce783de8d65bf2cdf1a2d12b2098a07087a3e00d571ff57a62d9": (
            "You tell a downcast apprentice about the time that very same mentor tried to stalk a leaf. A small purr breaks through the sniffling."
        ),
        # deputy
        "9c812322719233e360e03c14351055d98adac5832bbdcd9a111f6fd57e82b976": (
            "r_c:0 wants to know how often to step in when an apprentice struggles. “How long did your mentor let you try?” you ask. Slowly, a smile spreads across the warrior’s face."
        ),
    },
    "rare28": {
        # elder
        "34c962f484ae3d459523a9c5b6a03007a7548814fc0dfea7232142ee759d499e": (
            "You wake to a ring of anxious faces. Apparently r_c:0 couldn’t rouse you. You make a joke about finally getting some sleep, but it takes a long time to close your eyes again."
        ),
    },
    "rare29": {
        # elder
        "8d00c4711e07f9ad073220e3ee2100cd7b269e3860f196a2f2b286991459e8db": (
            "You try to imagine the life you might have led if you’d made one choice differently. It’s the small things you’d miss, right down to the dent in your nest."
        ),
    },
    "rare30": {
        # elder
        "93bb3c041e73a85164225fe84fb7c5504f4b6924dc738a83bc9d67ba308d4189": (
            "In your dream, a starry hillside gives way to a forest so dark you can’t see the trees. Something calls from either side. You wake with r_c:0 peering down at you."
        ),
    },
    "general18": {
        # deputy
        "45aa4546b571b80b326da97d647e0ff107f3dce69ed15c8a55a0aebf4fbbefe5": (
            "A thorny branch has wedged itself across the entrance. You call r_c:1 over to lift one end while r_c:0 pulls the other clear."
        ),
    },
    "assertive22": {
        # deputy
        "e9ec71256846e455def61f2dbf6dc79f81ea426eb8ab46f5a02d0b1aa6feb5f1": (
            "“I need more paws,” r_c:0 insists. You’ve promised the last spare warrior to a patrol. Your suggestion that an apprentice could help carry herbs earns you a chilly stare."
        ),
    },
    "assertive23": {
        # deputy
        "c03b08130b35bd09b0efeed347cc028d6c5e5ebc88a63f3cca83360210ff12d8": (
            "You hear r_c:0 and r_c:2 talking up ahead, but it’s the snap of a twig behind you that makes you stop. “If you’re going to follow me, r_c:1, at least try to tread quietly.”"
        ),
    },
    "stable27": {
        # deputy
        "ded243e56a89f9d9edba2cc58a99d7400bb950103dcde9bc920158133dcff617": (
            "You hear a warrior berating a tearful apprentice. “That’s enough.” Later, in the leader’s den, you ask r_c:0 to let the apprentice train with you for a while."
        ),
    },
    "stable28": {
        # deputy
        "53afaa85f62839e75ac65af7f73f0673c98fb4fab4dd79ab429bf76f56798a9a": (
            "You offer to tell the kits a story so the queens can rest. By the third retelling the queens are fast asleep. The kits are wide awake."
        ),
    },
    "stable29": {
        # deputy
        "954e221d78e7bd3092b9287313aeafefce5d6cfa428744bb062a802ba1b09cee": (
            "You sit with r_c:0, going over the names of cats you couldn’t bring home. “What would you have done differently?” you ask at last. The leader takes a long time to answer."
        ),
    },
    "stable30": {
        # deputy
        "00b8a881cacc735d871328b71d7b7cc89dd8f135347a803fb0f7b8735c71d4ff": (
            "The apprentices furnish you with bramble antlers for the nursery’s big performance. Halfway through the song you get caught in the den wall. The kits demand you do it again."
        ),
    },
    "stable31": {
        # deputy
        "ab368208897d2120351a56b267184f6de0835287cc8bd4a38b1ecd53d41fc005": (
            "You bring fresh-kill and camp gossip to a sick r_c:0. By the time you leave, the prey is gone and the leader’s asking what happened next."
        ),
    },
    "stable34": {
        # deputy
        "44330cc1c7bcf0ed2a038bed6ba8b32becee7ba90321ca66e8a79981224a191d": (
            "In your dream you call the cats together to tell them r_c:0 is dead. You wake before you can get the words out."
        ),
    },
    "rare35": {
        # deputy
        "38b32dc8eadd15c75a5048e9b864917c3711bfed4bd445200464fea589c773a7": (
            "You find r_c:0 awake too. For once, with the rest of camp asleep, there’s time to talk about the Clan without anyone tugging at your tail."
        ),
    },
    "rare37": {
        # deputy
        "d04e620fcd2700c6ddc6e7c09629add6df743c926aef47957055d4cd26a5e001": (
            "You take r_c:0 aside for a quiet word about {PRONOUN/r_c:0/poss} behavior. By the end of it, most of camp has heard exactly what r_c:0 thinks of you as deputy."
        ),
    },
    "rare38": {
        # deputy
        "e0def7b90829a362c3e6208ce2386247c53cd822f4bf0668e8ccb2ec37932796": (
            "“I chose well,” r_c:0 murmurs, resting a tail across your shoulders. “When it’s my turn to join StarClan, I’ll know c_n is in good paws.”"
        ),
    },
    "rare39": {
        # deputy
        "4f2e66eef0d5eb238ca40f32719f72a25f4e0d7092d60ba5fe6c5bf3603cc137": (
            "You finally ask r_c:0 why {PRONOUN/r_c:0/subject} {VERB/r_c:0/keep/keeps} watching you. “You’ll make a good leader.” Before you can ask if that was a sign from StarClan, r_c:0 is gone."
        ),
    },
    "rare40": {
        # deputy
        "43d7f46ce5776a9bb56ef26f042d834df3ac85b450ca473827ec1164cc1ce9b1": (
            "As r_c:0 speaks to the Clan about r_c:1, you hear the leader’s voice falter. One day it’ll be your turn to stand there and find the words."
        ),
    },
    "cool15": {
        # medicine cat apprentice
        "0aa6cc74cf09e4d8fe83ac5e1b01a2e43a6113eacd530de95c2681e3fbce6518": (
            "You tuck a few fallen petals behind your ears. Surely even a medicine cat apprentice can be the prettiest cat in c_n."
        ),
    },
    "neurotic17": {
        # medicine cat apprentice
        "7cb7b3b47302987cee11af656f9693b5932f36e04a0ae2eb16bd86acbdd8da6a": (
            "You find a sunny spot where you can see the whole clearing without having to explain why you’re sitting alone."
        ),
    },
    "neurotic18": {
        # medicine cat apprentice
        "0ab42d0dca43799ff4f33c40bd067cd0717930e3354474633cc992f225515a44": (
            "You’re wondering if the warriors would mind you joining them when r_c:0 makes room and calls you over."
        ),
    },
    "neurotic19": {
        # medicine cat apprentice
        "b661e6136f0b5d10d42e17a3293354843bb0230f25513ea58eaf3a57db810195": (
            "Before you set off for marigold, you ask r_c:0 to describe the flowers once more. You mouth the words to yourself all the way there."
        ),
    },
    "neurotic20": {
        # medicine cat apprentice
        "93d6e6792388b8e05b530bae3b50d9265dd457030bd70542b16848c11be7549f": (
            "You bring back a cobweb without breaking a single strand. When r_c:0 asks how you managed it, you start to purr."
        ),
    },
    "neurotic21": {
        # medicine cat apprentice
        "69af5ad213302b1e7e56dc78f6a358e71cc6ebc41ec0b687b3802ada0264400a": (
            "You settle down to hear another of r_c:0’s stories. You know every name and every turn in the trail. That’s why you asked for this one."
        ),
    },
    "neurotic22": {
        # medicine cat apprentice
        "dd76b435f3c9ba50cd4b9180083e9ffabfb4c2519beedbc2b3040c26f309a2a9": (
            "You wonder what r_c:0 tells the other parents when they ask how your training’s going."
        ),
    },
    "silly23": {
        # medicine cat apprentice
        "d173ef64dafc1caa43922c1f4c202aedc05b9fad657129a2d3c1bacc45bfeaba": (
            "You tell r_c:0 that mouse bile makes your coat shine. The kit believes you. Now you have to guard the herb store until you can convince {PRONOUN/r_c:0/object} you were joking."
        ),
    },
    "sweet24": {
        # medicine cat apprentice
        "9de9bd5c078f041cf4730df4eb0f834ad6feeb6375ae13fc37ec820c730283de": (
            "You scrape the last drop of honey from the comb. Somewhere in camp there’s a cat who’ll be very glad of it when the bitter herbs come out."
        ),
    },
    "sweet25": {
        # medicine cat apprentice
        "f4d72220ca1dbdbdbc40c677294cf82ac814aefd989865e515be11c9a23859fd": (
            "You ask r_c:0 the same question your mentor always asks the busiest warriors. “When did you last sit down and eat?”"
        ),
    },
    "unabashed26": {
        # medicine cat apprentice
        "de1cc80b613f0e6fe65e0afee3275236336c783eddf89fa5300380c919d1bb5c": (
            "An elder points out that this is your third visit to check for ticks. You find one behind an ear and hold it up in triumph."
        ),
    },
    "unabashed27": {
        # medicine cat apprentice
        "9476b777f3a147901d8c0093279fc6ec96bae1cebef663627c6a0ba5f88f936a": (
            "r_c:0 barely gets the words “wild garlic” out before you have to back out of the den for a breath of air."
        ),
    },
    "unabashed28": {
        # medicine cat apprentice
        "5af7e43d84647c528582d33d87b6731ae0549b465306b0008900825f332aedd5": (
            "You tell r_c:1 how quickly you found the marigold. Your sibling has already heard this story twice, but the part where you beat r_c:0 bears repeating."
        ),
    },
    "unlawful29": {
        # medicine cat apprentice
        "a4efe295275f53d0a88e8e0b48c4655f88c264a59e1d850c4f7f5a7f908bc5c8": (
            "Once camp falls quiet, you slip out to look for the herbs you ran short of this morning."
        ),
    },
    "unlawful30": {
        # medicine cat apprentice
        "f63446664c24cee826634b309f5d08ecf237dc88f1756a36c4154d1cf40bfbea": (
            "You’ve been trying a few ideas of your own. When one works, you have to bite your tongue to keep from telling r_c:0 where you learned it."
        ),
    },
    "unlawful31": {
        # medicine cat apprentice
        "83f155c55747c14416438981b18fedfbc97b04621c147c86fae8ae95a27ea7da": (
            "You keep the scrape on your leg out of sight. There’s so little left in the herb store, and the next cat through the entrance might need it more."
        ),
    },
    "rare32": {
        # medicine cat apprentice
        "77e9ead4eff3ca62328a7b4a9902e3719eab5da3e7612bebe7312460a7b27563": (
            "You follow a strange cat and step straight into darkness. Stars burn beneath your paws. As you describe it to r_c:2, you catch a glance passing between your mentor and r_c:1. Both insist you tell r_c:0."
        ),
    },
    "rare33": {
        # medicine cat apprentice
        "3320b5b3e13680d22813ff0bc18d78b4bd29c3fe0fbfd992d5281e8a560dbe77": (
            "Each time the wind stirs, you hear a voice begging you to listen. You prick your ears, but the next words never come."
        ),
    },
}

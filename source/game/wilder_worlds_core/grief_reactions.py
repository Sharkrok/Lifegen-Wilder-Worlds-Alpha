"""Individual reactions keyed by the original event so shared grief keeps its identity."""

from hashlib import sha256


def wording(template, key=None):
    if key is None:
        key = sha256(template.encode("utf-8")).hexdigest()
    return REACTIONS.get(key, template)


REACTIONS = {
    # child comfort
    "bd298a8b5e2c0c8584fc594e61bb53c71f220910167ab45e7c5b51b5d881aeaa": (
        "Whenever someone died, r_c would find m_c and curl up close. Where can r_c go this time?"
    ),
    "b7c206c8b677a336a5d2f8fcf93f5fce6ced37e0b9532a614458f391cdb46b4b": (
        "A few heartbeats beside m_c are all r_c can bear. The one cat who could have made this easier is gone."
    ),
    "7c71598d89560711ea70e2f33f0efe24099bf663d7185db1e343d42fb6d02feb": (
        "What r_c wouldn’t give for one last breath of that familiar scent. No one has brought m_c home."
    ),
    "3bf2da3a972fb9a29eaf06143221e3d89e8f2596d886663f046c76e4ac05eac7": (
        "Just being near m_c always brought r_c peace. Now the sight of that still body brings a sob instead."
    ),
    "ba2c2150f6c78381a39d92ee3ddfc8475f21b2c52e42ad293a0958dc29f4d11e": (
        "r_c hopes c_n will find the body of m_c someday. “I just want to say goodbye.”"
    ),
    "ec512f69ccd8cc585c2546091380b1d8a33cb6a2367a25e8e9e474dca5a7e7da": (
        "“I always felt safe with m_c.” r_c trails off, and the rest of c_n gathers close."
    ),
    "b25c3a8e766c18c107c191496c7efa29f4c6b50fe5b0a8be7b65ec6308212214": (
        "r_c can almost feel a familiar tail curl around {PRONOUN/r_c/inposs}. Will it always hurt this much to think of m_c?"
    ),
    "a69e3d684ae7d424235dccf7a9f1b99da52ec372677fb082fc908c07a061e60b": (
        "r_c tries to tell a story about how m_c always knew just what to say. Halfway through, r_c turns to m_c for help out of habit. That’s when the tears come."
    ),
    # child like
    "dab732795769325c38ae9acb2f619b39da954d82b67117ee330c0717af4a214f": (
        "“How am I supposed to do this without you?” At the vigil for m_c, r_c means to whisper. It comes out almost as a wail."
    ),
    # child neg comfort
    "10db5fb41bbfdc1ffe462580de6c2237b6ca1db4d01e356ada53d06911689bca": (
        "r_c nods politely while a Clanmate talks about the comfort of having a parent to turn to. What a strange way to remember m_c."
    ),
    # child neg like
    "e8911ba19cd73928c500cb7897254e8b92adc0936b404d78c03117a378c6d0fe": (
        "“But m_c was your parent,” a Clanmate says. r_c turns away. “Only when someone was watching.”"
    ),
    "4d0e18564212a4e4f82a6ae024634d6989a8abfc66b19cd1ab675d178e1819a0": (
        "r_c thought losing a parent who’d caused so much pain might come as a relief. Now that m_c is gone, it’s hard to feel anything at all."
    ),
    "ebaee0bb415ba7153eafaac609667dc17193225f0382360e1f14434126f5a0ef": (
        "“When did m_c ever look after me?” r_c refuses to sit vigil."
    ),
    # child neg respect
    "56e7f94799079fba2e2a4fef95fb284d39f7dd15e04f5d3bb957f245f4cee158": (
        "As the vigil ends, another voice in c_n pipes up about how m_c will live on through r_c. Just once, it would be nice to hear a compliment without a comparison."
    ),
    "213d8cfdd1cba2d7f4daab4ea222e411bc94e0d8b4c18158db6752dbe7e498bc": (
        "r_c puts on a suitably mournful face. In private, it’s a relief to know the comparisons with m_c can finally stop."
    ),
    "a942256c452d67594f947adb789fcad497acbf78ff52bf02751c56d6b49fb8a5": (
        "Every word of praise c_n has for m_c makes r_c bristle. Even now, there’s no escaping that shadow."
    ),
    "9e328dfbc7ed26f1ffd2078ebe46b3813203102bbe403fec39eacb2be52b47f2": (
        "r_c studies the body of m_c without a trace of grief. Is this the sort of death everyone will expect of {PRONOUN/r_c/object}, too?"
    ),
    # child neg trust
    "0c4d15c7341152b1d3b25fad626d43633fd70276105e108fbae678f765d14425": (
        "From across the clearing, r_c looks at the body of m_c. At least there won’t be any more lies."
    ),
    # child respect
    "2d72098cfe653618f9750a6814791a622064af6c517f7e57ae33a2f46f3d63ec": (
        "r_c crouches beside the body of m_c. “You always knew what to do. What’s going to happen to c_n now?”"
    ),
    "30183c04acb08284c04d315254574ea4a4f32ba5398815fdf45820a148bf1740": (
        "r_c always thought that if every cat in c_n could be a little more like m_c, there’d be nothing to worry about."
    ),
    "7a8dbccc14728356ea491a524a2d5398675110c7b1264a63f291a0530d1174e5": (
        "Whenever r_c had a hard choice to make for c_n, one question helped. What would m_c do?"
    ),
    "bda4622136d931504475fece6bbbc5d15ed6052b89f2ba238b883cd775857ee4": (
        "r_c finds a quiet place to say all the things m_c should have heard in life. “You taught me more than you knew.”"
    ),
    "bd5dec90f02a18f082bfe974f1ac55709e6218bcf032a8e0739b3bf8e6ea20b6": (
        "It takes losing m_c for r_c to realize just how much faith a kit can put in a parent."
    ),
    "0731bb5079c365079f43478117b43d1e007c72be7c33940a518eb876702bd767": (
        "Pressed against the cold flank of m_c, r_c whispers, “I loved you. I wanted to be just like you.” If only those words had come sooner."
    ),
    "2242a9b5c44aab5e6d11763a979dcbae81f7130b49af65bc9ca7a97aba5865d2": (
        "r_c presses {PRONOUN/r_c/poss} muzzle to the cold cheek of m_c. Where did that spark go?"
    ),
    "da1b40adf4a3757e36df5acb9f3cd67f5cbfd8b980fe26a78a84908443708fde": (
        "r_c stares at the body of m_c. How can c_n carry on without the one cat who always seemed to hold it together?"
    ),
    # child trust
    "74c72891d3fd11b6923a3cc82fc4894805cd48baa2c6a2212609c079dd6a1e46": (
        "r_c always thought there’d be another day to spend with m_c. Now every missed chance hurts."
    ),
    "e86543916bd9b51e6fe8ce2d400db1b8c71f8620f6f38994fa5af75b44001925": (
        "With m_c close by, r_c had always felt safe. The world seems much bigger tonight."
    ),
    "3a267ef369ff31234c680f5ba11478a136200b3a76da71c7c6e5d62fab1b168e": (
        "r_c had seen m_c pull through so much that nothing seemed capable of taking that life. Then the body comes into view."
    ),
    "f623d3355224dcfc2dc27a2924589640de6ba9c09237e6c91ceec7841e7fe2e7": (
        "r_c stares at the body of m_c. It never occurred to {PRONOUN/r_c/object} that a parent could be gone so suddenly."
    ),
    "09396a8426493da197b3a99dc06c2f08e6d8a697ec8e70ac537121b3af0687d5": (
        "“I could use your advice, m_c.” r_c looks up at the stars and waits."
    ),
    "6dd0984a87a77b38be1c894e20d986b988fb157c8eb4daac099b08d67a6b2682": (
        "r_c used to think nothing bad could happen as long as m_c was nearby. It’s hard to feel safe now."
    ),
    # general comfort
    "22b51035a37fb1254b7f9e5f640c3f9df790c5e6a7bd6b5d9e0393bd2e0ec220": (
        "“How do we keep this from happening again?” r_c asks. It’s easier to think about that than to think about losing m_c."
    ),
    "2c01eb6d46c702c5877b5ff5817aa965e83a9a2c3d0cbed128abcad8a1ea7907": (
        "r_c carries on as usual. A few Clanmates whisper about how little the death of m_c seems to matter. If only they knew how hard it is to stop moving."
    ),
    "252838d88a2e8ff476d73107c7d644cdade4cafe41a6fd8758caebece4f4e914": (
        "A Clanmate settles beside r_c at the vigil. “Will it ever feel like home without m_c?” r_c whispers."
    ),
    "150e64e09e4f0ed6827d70f09a6aa7b83074d88c0db9efbeaa8759570a18046a": (
        "“There was this one time, just me and m_c…” r_c swallows hard and slips away from the vigil before anyone can see the tears."
    ),
    "dfb9049e434aca8d9c2c2ef5e05cf7bbc21f4f00d8d0d0ddc1e910daec67871f": (
        "r_c bolts from camp at the news. By the time the urge to run fades, most of the vigil for m_c is over."
    ),
    "e33f57080f875f0514684c7823254cc20a612efc7608cea91d9416371c79c267": (
        "r_c wears a path around the edge of the vigil. “It’s not fair,” comes a low growl. “Why m_c?”"
    ),
    "066127af54b4b3ca89a400e57b693c71f30963398f6cacdfea1a8b4d21c927ca": (
        "r_c throws back {PRONOUN/r_c/poss} head and yowls at the stars. “Give m_c back!”"
    ),
    "1d0f6843159839a7adcfe8f0246ee2884108735acfe7b1c37a2a92bec78e4237": (
        "r_c has never been afraid before. Then again, there’s never been a tomorrow without m_c."
    ),
    "e0ee568375060452dffa522a3dcfa30f51066c935cf002de90cf9e6b3363e281": (
        "“Wait! What if m_c comes back?” It takes several Clanmates to coax r_c away when the vigil ends."
    ),
    "97c37e3e7a79b0e5459e371072929bef7070e9fba15731f4240313a257c721aa": (
        "“You can go home if you want. I’m still looking.” r_c calls for m_c until {PRONOUN/r_c/poss} voice gives out."
    ),
    "248424f122f4ebe290e03a307722ec6043fdaf2a11c10cf64e7eb6bf1ae9fbac": (
        "Until today, r_c had no idea how empty a camp full of cats could feel. Every gap in the crowd ought to have m_c in it."
    ),
    "3a38576d39f70495ace40ed1ef503df1e0dcfd7bff2f409cfcd6a406fc9d731e": (
        "r_c carefully smooths a stray tuft of fur on the still body of m_c. One small kindness in return for so many."
    ),
    "027eb69416aa539146563cdd3eee7acf50dec896cef6bd6a2209cc77e3230eb5": (
        "Every time r_c finishes a chore, another one turns up. How much of this did m_c used to do?"
    ),
    "2e798495f0bdd4de342159d26a9b45a83d6266715a17fe537f49f98d3ce7379e": (
        "“Enough!” r_c turns away, blinking back tears. No kind words from c_n can bring m_c back."
    ),
    "ba0902158ad72a64c21e6089c722e027ac2a016d81941dd2eb1eb1ff01912dc4": (
        "At the vigil for m_c, r_c looks around at all the bowed heads. How will any of them get through tomorrow?"
    ),
    "cde71c9b1116ed8840609527e416fa2944c6c6516897ef4f68abdc92773aee87": (
        "r_c has always counted on m_c for help through the worst days. Who will help with this one?"
    ),
    "9f2a093e635adaacf9599d90124180516ec17704d1e77d312c1831bbaab588c1": (
        "“Please don’t send me away.” r_c digs in {PRONOUN/r_c/poss} claws. “I’m not ready to say goodbye to m_c.”"
    ),
    "f9a655682fff01b69de8b915a72c405f4f5ec2f947a082ca7ba07f6588af0b83": (
        "r_c is startled by the first tear. Then the memories of m_c come pouring in, and the tears won’t stop."
    ),
    "a929da0de1913fda55f11b6cd6b4581d8050ae93e038adfbd857f3ca3bc7d11e": (
        "“Give m_c back!” r_c cries out again, as if a louder voice might reach StarClan."
    ),
    "3181770ab8f865eb2144e57a98a8554e93c6d1da5202eed3b840c1a942bde71a": (
        "It’s hard enough for r_c to bear losing m_c. Hearing the others cry makes it hurt all over again."
    ),
    "556eda7de306882f57ffa9e1e7286716309dd6fa5e65cb99f61056627a97aa62": (
        "“I won’t forget you, m_c.” r_c barely gets the last word out."
    ),
    # general like
    "9571ce890389e8ed14e558e380915b7868cad564a6221cac234415b75497df7a": (
        "r_c tries to tell a Clanmate that m_c is gone. Each time, the first word comes out as a sob."
    ),
    "2663ca2566427cd04e401d83be96b3b3b9af5be451bfd756b5150e92a7cfb2b1": (
        "Partway through a story about m_c, r_c falters. For a little while the clearing falls quiet."
    ),
    "c3be6788ab04aa7150cdb45e6b6de4d47e58434af470ee784ff7ae951afe08a3": (
        "At the vigil for m_c, r_c flinches away from a comforting touch. “Please. I want to be alone.”"
    ),
    "e1f0845e0e8573f8f136be6db19d443581a0dde809c14922e7391b77279cc479": (
        "“But I spoke to m_c just yesterday.” r_c keeps saying it, as though someone might finally explain."
    ),
    "f2c5b42d1f74e82dcc5c09112e54b13088305663b52c107bfa2da010035f4f98": (
        "One more nest needs fresh moss. One more Clanmate needs company. Anything to keep r_c from thinking about m_c."
    ),
    "ed37ff2cc8deeca77bbaf72b4f1a0ad5b0761ffe8cfc53dca704a4bde686fd31": (
        "r_c shivers through the vigil, looking up at the stars. What was m_c thinking about at the very end?"
    ),
    "a16bda3e3ac30b58c2943fdba5a5e6b8a1d5bcf84b13391e483e2534d2412d3b": (
        "r_c lies awake wondering about those last moments. Did m_c know how much love there was?"
    ),
    "b3e09463c1207726d47c07fdd42cb4a58f34b4f3e65f0a793bd001b773d3a45e": (
        "r_c starts to speak about m_c, voice steady at first. Then comes a sharp intake of breath. “Can someone else take over?”"
    ),
    # general neg like
    "f313447711b78e9deba5161d674df3c366eb45dab75156d90e8d7b23d13e47c6": (
        "As word of the death spreads through c_n, r_c scoffs. “Since when did everyone care so much about m_c?”"
    ),
    "5c47c38acf45c52d7079fa6517840942be4b42268b47f96b47e9264258411af7": (
        "r_c watches the mourners in disbelief. “Am I the only one who thinks we’re better off without m_c?”"
    ),
    "32768d3655f793be4a39e346ddc4f75ec58039423accf3e8f4ca62e5038d69dd": (
        "“Honestly?” r_c mutters. “I’m surprised m_c lasted this long.”"
    ),
    "bc4389da483f1b1a20e5eb88f8df84d11b9d39198830e438d160f9e87e8879fb": (
        "r_c bends low over the body of m_c. “I hope the Dark Forest takes you.”"
    ),
    "b3ee37b4c92f121d996625ee4b542afbe83ad8e8879a8853ec3b7d192a78e754": (
        "When a Clanmate offers sympathy, r_c gives a short, sharp laugh. “Save it. For all I care, m_c can rot.”"
    ),
    "0cc37c215dac10bd1b9fe4a607fd94a2d6f7ec9038776f7b33620dcf067d905c": (
        "r_c searches for a kind word to say at the vigil for m_c. Nothing comes to mind."
    ),
    "d1be74104c88f360ffb047c51a96c343e8f8b9b85662f7728379003816f68c45": (
        "r_c walks past the vigil for m_c without slowing down."
    ),
    # general neg respect
    "0d3a7a471ac593584bdc8dcb22292dffcacda270992c31662cb6f49d4aafee09": (
        "r_c steps out into the sun. For once, there’s no shadow of m_c to stand in."
    ),
    "53d0e493c93fb5b8ab3f80d8a58a21ae22e5b1acb19ba8cb1046186fd44c292e": (
        "For once, r_c doesn’t envy m_c. Nobody would want to trade places tonight."
    ),
    "5f62e4157f9337aa631dea38fc553e13918fd12f9ad4e33c79b2dc9b71a51d8c": (
        "r_c can’t help thinking how much easier things will be without m_c in the way."
    ),
    "3c9555d922fe5088a636c9c4b9d46d9a0411f6ccbbfcb6202f2572b3a8550f45": (
        "r_c lets out a breath. At least no one can ask why {PRONOUN/r_c/subject} can’t be more like m_c anymore."
    ),
    "27abd49bc5ce10fdc97ff1c677b8e5eaf8bdfafbd1887e6ef411e9d35acde59b": (
        "r_c gazes down at m_c. Who’s left to beat now? It never seemed possible to miss a rival this much."
    ),
    # general neg trust
    "1271b858297e134910f5ecd1889c73cb5cc70fe085a54eb880900f866ea2e246": (
        "r_c never trusted m_c. That doesn’t mean the Clanmates who did should have to grieve alone."
    ),
    "f1931084c97b00c6ebfaa2ed6702f8f0f3bbacf66d67eef6c6011b9385629885": (
        "r_c watches the body of m_c for the smallest twitch. “You can stop pretending now. You’ve fooled me long enough.”"
    ),
    # general respect
    "767c75cf8ad055e22b3ee9f788afe4b988b087d6604f02b7eb59c16d29abc266": (
        "Someday the nursery will be full of kits who never knew m_c. r_c resolves to make sure they hear the best stories."
    ),
    "6f0597913161692d4928dc035fe8e3e09070b57cf3d868849c8bc5914f7af331": (
        "“If anyone in c_n needed a paw, m_c was there.” r_c pauses. “Usually before you even asked.”"
    ),
    "ad2cbf997985dca8902676f5432180e6857989a365e5d0c57db3a4eb06a55253": (
        "r_c remembers how m_c always managed to be in the middle of things. What will c_n do without that first eager offer of help?"
    ),
    "f2d41f13928dee9052d8ea1c29b386b8aa0a938fb4caa9e7772860702b0336f0": (
        "“I wanted to be just like you.” r_c wishes m_c could still hear that."
    ),
    "978571d5590daa493c508505fc01d6af1b1302e9d273bb57b672875a1b164b4a": (
        "r_c stares at the small, still shape in the clearing. How could everything that made m_c so remarkable disappear so quickly?"
    ),
    "1540537444dd48955002b404f4647f038954e33ecf5dfbf4740378bca94b3f0a": (
        "r_c starts counting all the Clanmates m_c helped and runs out of claws long before running out of names."
    ),
    "ae2a2d35e62e74674724d3950a2a48d91fc597cbb3fd222f4da2851117ef3c1d": (
        "Whenever r_c felt like giving up, the example of m_c made it easier to try again. Today it’s hard to know where to start."
    ),
    # general romance
    "c15810022fc13bc6b0c7ddcea3abd9ae1cceaa724289b8cba865ac40ea4c4bf6": (
        "r_c lies awake with a thought too frightening to say aloud. What if m_c simply got tired of all this and left?"
    ),
    "16224a9c49db5f28b7e7d2931d75a4f2b9f13c1456c6223eb3a8371770bf9985": (
        "“Please, StarClan. Let there be some mistake.” Even now, r_c hopes to hear that m_c is safe."
    ),
    "51984d54b38b6f9089e8e87e644c510a0c99b6343f2ec91684ad2d579c5b4b08": (
        "r_c waits for the others to drift away before approaching m_c. “I thought we had time. I thought one day we might be mates.”"
    ),
    "af88c4d0b8f46ae3258a33a8a65e63eabb661e2dcdd01ef6813b05145de9edab": (
        "At the vigil, r_c tells one story after another about m_c. There are so many little things worth remembering."
    ),
    "963aa60cfa55fc1836bcef8916e87502546f2188d87dc7edcb333ce3e211c82d": (
        "r_c looks down at m_c and thinks of all the places they meant to visit together. They’d thought they had a lifetime."
    ),
    # general trust
    "3ee72fc3d9ef40f75149ca18d768f57705c7c2ab80d39d6e17a5761ec789fc22": (
        "r_c can’t look away from the body of m_c. How can someone so steady look so small?"
    ),
    # mate comfort
    "ece28beb7f5bc5ced182f29226f1201cc7edccf8065700a83956f055793c70c8": (
        "“Rest easy, love,” r_c whispers to m_c."
    ),
    "508f52c5f1f1995baa5225228dd450cfc62e27cc683be21196f7a3ac40ce79e7": (
        "There’s no body to bury. All r_c wants is to touch noses with m_c one last time."
    ),
    # mate neg comfort
    "2ead705c4bdeb3b13977cc7c3869084f51f7245b22809f23abdd2682ecf2a2a8": (
        "Everyone expects r_c to be heartbroken. How could they understand that for the first time since taking m_c as a mate, it feels safe to relax?"
    ),
    # mate neg like
    "b6f10f3766526f76e9abaa77d78af53e88cab3bebfd8e944b4c2efdb194d1fb6": (
        "Everyone seems to expect tears from r_c. How could anyone understand what a relief it is to be free of m_c?"
    ),
    "86eb2daadcd078f8b41664447b22b7a3e17c598168409c080400f644fc839f21": (
        "r_c tries to remember a good day with m_c. It takes a while, but one comes to mind."
    ),
    # mate neg respect
    "e4ec70e474c7656e2f04dc8233b6964b4f428594ab0e22536976181df819fd7c": (
        "r_c tries to put jealousy aside for one night. “Whatever happened between us, m_c was my mate. I’ll stay for the vigil.”"
    ),
    # mate respect
    "eac135010f80edc8a7ff6e7d9b7f0074d1d8df7df744ac127c2761aefb35eda0": (
        "At the vigil, r_c tries to explain what it was about m_c that first felt like love. One story turns into three."
    ),
    # mate romance
    "0b6359f2a33e0b26c3ced50d55f3a91ca64cd0fe5e5ce52ffb3353113a9c02f8": (
        "r_c checks on the other mourners first. Only when everyone’s settled does r_c dare lie down beside m_c, nose pressed to a mate’s cold pelt."
    ),
    "6961f6995614a568fc4129c85c288b91b7c18e62e699f62a2305537dd28dc34d": (
        "r_c arranges the little treasures from the nest around m_c. For an instant, it’s easy to imagine a sleepy voice asking what all the fuss is about."
    ),
    "479699cd898b821d44215b140c70e001c207db25bcedb3f43fe465d9fe6e61f5": (
        "Until someone brings a body home, r_c will keep waiting for m_c. The thought of loving anyone else feels like giving up."
    ),
    "48f3e7e5412b38d1b92755f460a16c1372e39b97eafd2fc11dabf72620213028": (
        "“What if m_c comes home?” r_c can’t bear the thought of ever taking another mate."
    ),
    "98d29b9f594df34581a0cd2a88635af108aa279cb810c1826a5bef7280ccff76": (
        "“I’ll wait for you,” r_c promises, nose resting against the cold cheek of m_c. “Until we meet in StarClan.”"
    ),
    "facfbf2a765dc475b96c757ed76becce18cebb2ff84ca682939b0aaf8d2db463": (
        "From the nest, r_c keeps watch over the camp entrance. Maybe the next cat to push through will be m_c."
    ),
    "c947774d47e589852a10bdc20f2b40277434767cb44398c632c6c1635ab4a5d9": (
        "The sun rises. r_c stares at it, almost offended. How can a new day begin without m_c?"
    ),
    "e0ca181afb574b9731031ad1ae738d5a90e896728afd375a8cb83516b05db6b2": (
        "“You can’t have m_c!” r_c yowls at the stars. Come dawn, the search will start again."
    ),
    "d407a22b566b7e8bf096514b415210dcb377737f68ce61cdb9de015d990edef6": (
        "As soon as m_c is brought home, r_c buries {PRONOUN/r_c/poss} nose in the cold fur and sobs."
    ),
    "901a1cb4b720002fb1e711eae2902d052388feb79fe2fce436f7a820c3dd8e26": (
        "“You said you’d stay.” r_c lies awake, wondering whether m_c is really dead or simply chose to leave."
    ),
    "0699eaef6cfc3b7a8f7ce097c68fb4d98d32028128f0995ffa323b9ed9f6b75e": (
        "r_c waits for m_c to open {PRONOUN/m_c/poss} eyes and laugh at the fuss. The clearing grows dark. It never happens."
    ),
    "04a1d293270acf3e0cf1fc08ffee284dc75a4a02301fe5360486852fdced94e6": (
        "A wail from the usually quiet r_c silences the Clan. Someone moves aside to make room beside m_c."
    ),
    "a10fae31665db908dbc7727a9f55e2c05b402e3cabba97666f2a55cc05933777": (
        "r_c waits for the clearing to empty before keeping vigil for m_c. The others have enough sorrow of their own tonight."
    ),
    "a5007d76a132bb69ed5f784e22d7b5be26b89022c4143b9a4e1a50194eeda1c3": (
        "r_c looks down at m_c. It’s been a long time since the world felt this lonely."
    ),
    "ff59be8c995073a7afe75692b341aac58679831482bd3f84159a2be400738be8": (
        "r_c stays silent through the vigil, gives m_c one last lick between the ears and slips out of camp. No one follows."
    ),
    "57dfeee7445a186b0c2f388611c5a8e2a18767971a6fd032240225cd087d4a3b": (
        "r_c digs {PRONOUN/r_c/poss} claws into the ground beside m_c. “Whoever did this to you will pay.”"
    ),
    "fea541b872b553357e2b5e8db3768cc428f10dbe123345dfb9c07a91e68f2b2d": (
        "In the days after m_c dies, Clanmates share their meals with r_c. Tonight there’s fresh moss in the nest, too. It helps to know someone noticed."
    ),
    # mate trust
    "7c28826c7216801d3f062e3bdc0503049d6a76b8dff6dec8b7732cf69bca5fc4": (
        "Halfway through a painful thought, r_c decides to tell m_c. Then it all comes back. Who else would understand?"
    ),
    "c3863b83c1040b87671b30503d20f8c760576366f3bec18ff4bb7903183b13b2": (
        "For so long, the first thing r_c did when trouble came was look for m_c. Old habits are hard to break."
    ),
    "f45203ba6ee00a6fab701fc0fb2fd6f2a3a5429fa4ba1dc90bb53bb5e02f85c1": (
        "At the vigil for m_c, r_c can barely speak. A glance from {PRONOUN/r_c/poss} mate used to settle those nerves."
    ),
    "c6b25d7b16c674feaf730702bb8a7eae97fff567295b4b12239714238b50d8d6": (
        "r_c lies beside m_c, waiting for the familiar nudge that used to mean everything would be all right."
    ),
    "11098f1d94143fe1b387eb278c191b8733e8f75bd36259b8efeef38b5ef40b6b": (
        "r_c meant to speak at the vigil. The trouble is, m_c was the only cat who could be trusted with those words."
    ),
    # parent comfort
    "bf3e4746c17f12d906bb87e373407c1ece80ef8631b60c8d6acf8dc7bafd5a5a": (
        "“I was happy just to see m_c coming,” r_c says softly. “Right from the first day.”"
    ),
    "7f7a9ed2d33842653ea4fd7e64bb878caba93cc27b9dcf74788c8cc139501971": (
        "Just seeing m_c used to warm r_c right through. How can losing one kit leave such a chill?"
    ),
    "223b1dc26018bead2e6f06f7d865a0c5b8f1273f2944929c1d1126fc333a187a": (
        "r_c remembers sitting with m_c for hours without saying a word. The quiet felt different then."
    ),
    # parent like
    "b379ac127afe14962f7a414131868c06b7b4a9fc553f1cecce988852763b9ced": (
        "Every trail through c_n territory reminds r_c of little paws racing ahead and all the things m_c meant to do one day."
    ),
    "f228ecfee98f095208b33a89d098fb2b57679f15ea07bb850e17fba291e2b29b": (
        "r_c stops halfway through a story about m_c as a kit. A shaky breath, then another. “No, let me finish. This was the best part.”"
    ),
    # parent neg comfort
    "4133e00c54ebc04e65b322722c05e47ec3c40a2a69717a575211cb56cc523d93": (
        "r_c won’t sleep. Without a body, how can anyone be sure m_c isn’t out there planning something worse? It takes half the night for the others to convince r_c that m_c is gone."
    ),
    # parent neg like
    "44316563ec63c6c2f0232955e25de6bab1a1f55c43ea33cc6b28dead693f896c": (
        "r_c looks down at m_c and waits for the tears. Nothing. Just the familiar sting of being let down."
    ),
    "e03e5c145e2dec53bf3c61b5ae56d79c9279b4c12b23161c2c46591841670036": (
        "r_c feels a flicker of relief, then shame. What kind of parent wishes a kit like m_c had never been born?"
    ),
    "b67981e3db35e7e7a0317c94de8f77d3be99edcb876a32333558ac27c164af90": (
        "r_c grooms the fur of m_c and sits through the vigil. It’s what a parent should do. Why is it so hard to feel what a parent should feel?"
    ),
    # parent neg respect
    "c41e1ad7da4fe98e44be419497bace89f194f20ecc8ab58652fc3808d1001784": (
        "r_c feels a stab of guilt. Even now, it’s hard to let go of the resentment toward m_c. Should a parent ever feel that way?"
    ),
    # parent neg trust
    "f2297ecb33712eeacee9eac1bae3f03c6212d0f05b8f79863f663bc6dd984922": (
        "r_c searches every place m_c used to hide as a kit. “You’ve lied to me before. Please, just this once, let it be another lie.”"
    ),
    "0e6fab5c48c8f6f588d35a37033d1cb90d830427dae13b2835de0fda14b85318": (
        "r_c looks down at the body of {PRONOUN/r_c/poss} own kit, m_c. Instead of grief there’s relief. No more lies."
    ),
    # parent respect
    "cab71dd17b1119b78f157cb6b429498795dfb99966d8e0a88024e74df9e9d1b4": (
        "Every kind word about m_c brings a little swell of pride. “That’s my kit,” r_c murmurs. “I just wanted a little longer.”"
    ),
    "0ca4e726a9e8d1a19318df7ee4e62d043514985a18d6e246b27a5636a60ec8f1": (
        "“That’s my kit.” r_c holds m_c close, still fiercely proud, still unable to believe it."
    ),
    "8e08c5b0eb671d9ebb978888c35aabd8b7c80b00710b9fb30059ae758b715609": (
        "“Did I tell you often enough?” r_c whispers at the vigil for m_c. “How proud I was of you?”"
    ),
    # parent trust
    "0c12a386ff78c994c6dadcf4be91aa612effb4398b44a2e92117c64faf3c407a": (
        "Wherever m_c is now, r_c hopes one thing was never in doubt. “I was so proud to call you my kit.”"
    ),
    "a356322efbcdf67bcc864f3de915c4a04129f9b8fa43eeec92fcb21a77de5c42": (
        "Before c_n buries m_c, r_c leans in for one last nuzzle. For a moment, every triumph comes rushing back."
    ),
    # sibling comfort
    "8671b17e2956c048bda3700828fca04ed9d23989815858b2b149c0662ad4fc01": (
        "r_c turns to share a thought with m_c. For a heartbeat it seems so strange that no one’s there."
    ),
    "a5163e505b192d3f1b3805e8463d157ec3db4c56590a52d05efc58e9a7d090f3": (
        "The last time r_c spoke to m_c, it ended in a quarrel. Tonight a whispered apology drifts up to the stars."
    ),
    "d5add60e98a1dbf161a085dc9efd88f98d097f4f00edba40fd0180bff0cc00c8": (
        "r_c swallows hard and goes on with the story. That’s what this vigil is for, after all. Everyone should know how loved m_c was."
    ),
}

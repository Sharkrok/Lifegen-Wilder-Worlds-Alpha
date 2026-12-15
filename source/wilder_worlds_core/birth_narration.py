from hashlib import sha256

from .hearing_jurisdiction import current_group, member
from .parentage_visibility import public_blood
from .pregnancy_announcements import reaction
from .services import optional_callback


CHANGES = {}
ARRIVALS = frozenset(
    ("birth_no_parents", "birth_one_adoptive_parent", "birth_two_adoptive_parents")
)
RECEPTIONS = {
    "welcoming": (
        "Clanmates greet your arrival with warm purrs and offers to help care for you.",
        "Fresh moss is brought to the nursery, and Clanmates offer to share the work of caring for you.",
    ),
    "wary": (
        "Some Clanmates offer a welcome, while others quietly question where you came from.",
        "Curious questions follow your arrival, mixed with quiet offers of help in the nursery.",
    ),
    "hostile": (
        "Angry murmurs follow your arrival. Other Clanmates push back and help prepare a safe nest.",
        "Some Clanmates complain about taking you in, while others insist you deserve shelter and care.",
    ),
}
ONE_NEARBY = (
    "m_c rests beside {insert}, close enough for your small paws to brush {PRONOUN/m_c/poss} fur. Your eyes remain closed as you settle against the bedding.",
    "In the nest, {insert} nuzzle toward m_c. Your {PRONOUN/m_c/parent} stays beside you as your restless movements ease.",
    "m_c is beside {insert} in the nest. You press a small paw against the bedding, then nuzzle into the warmth nearby.",
)
TWO_NEARBY = (
    "{cap_insert} rest in a nest beside m_c and r_c. Your small paws knead the bedding before you settle again.",
    "m_c and r_c are beside {insert} in the nest. With your eyes still closed, you nuzzle toward the warmth of their fur.",
)
MANY_NEARBY = (
    "Your adoptive parents, multi_cat, settle around {insert}. Small paws brush their fur as you nuzzle into the bedding.",
    "{cap_insert} rest in a nest with your adoptive parents, multi_cat, nearby. Their warmth shelters you as you drift to sleep.",
)
NO_PARENT_NEARBY = (
    "No parent is beside {insert}. Your small paws reach across the bedding as you mew for warmth and care.",
    "{cap_insert} stir in the nest without a parent nearby. Your eyes remain closed as your small mews call for care.",
)


def conceivable_mate(first, second, game, same_sex_birth):

    if (
        second is None
        or second is first
        or second.faded
        or not second.age.can_have_mate()
        or not same_sex_birth
        and first.gender == second.gender
    ):
        return False
    if not second.dead:
        return True
    from integration.quarter_moon.clock import Calendar
    from .death_episodes import saved

    row = saved(second)
    if row is not None and "tick" in row:
        now = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
        return 0 <= now - row["tick"] <= 9

    return type(second.dead_for) is int and 0 <= second.dead_for <= 1


def present(parent, actor, owner, game):
    if (
        parent is None
        or owner.all_cats.get(str(parent.ID)) is not parent
        or parent.dead
        or parent.faded
        or not parent.in_camp
        or parent.status.group_ID != actor.status.group_ID
        or parent.status.is_lost(actor.status.group_ID)
        or parent.status.is_exiled(actor.status.group_ID)
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(parent)


def attendance(kind, first, second, adoptive_ids, owner, game):

    actor = game.clan.your_cat
    from .initial_parentage import read, UNNAMED, ONE

    initial = read(actor, game)
    if kind in ("birth_no_parents", "birth_alone"):
        return None, None, (), NO_PARENT_NEARBY if initial is not None else None
    adopted = kind in ("birth_one_adoptive_parent", "birth_two_adoptive_parents")
    if adopted:
        candidates = [owner.all_cats.get(i) for i in adoptive_ids if isinstance(i, str)]
        expected = 1 if kind == "birth_one_adoptive_parent" else 2
    else:
        public = set(public_blood(actor))
        candidates = [
            parent
            for parent in (first, second)
            if parent is not None and str(parent.ID) in public
        ]
        expected = 1 if kind in ("birth_one_parent", "birth_one_parent_outsider") else 2
    nearby = list(
        {
            str(parent.ID): parent
            for parent in candidates
            if present(parent, actor, owner, game)
        }.values()
    )
    one, two = (nearby + [None, None])[:2]
    if len(nearby) > 2:
        return one, two, tuple(nearby), MANY_NEARBY
    if initial is not None and kind in UNNAMED | ONE:
        options = (
            TWO_NEARBY
            if len(nearby) == 2
            else ONE_NEARBY
            if nearby
            else NO_PARENT_NEARBY
        )
        return one, two, (), options
    if len(nearby) == expected and not any(parent.not_working() for parent in nearby):
        return one, two, (), None
    options = (
        TWO_NEARBY if len(nearby) == 2 else ONE_NEARBY if nearby else NO_PARENT_NEARBY
    )
    return one, two, (), options


def corrected(rows, changes):

    result = list(rows)
    for index, original, text in changes:
        if (
            0 <= index < len(result)
            and isinstance(result[index], str)
            and sha256(result[index].encode()).hexdigest() == original
        ):
            result[index] = text
    return result


def pool(source, kind, residence):
    return [
        text
        for place in ("gen", residence)
        for text in corrected(source[kind][place], CHANGES.get((kind, place), ()))
    ]


def reception(text, kind, owner, game, choose, *, locale="en"):

    if (
        locale != "en"
        or kind not in ARRIVALS
        or (group := current_group(game.clan.your_cat, game.clan)) is None
    ):
        return text
    roster = [cat for cat in owner.all_cats.values() if member(cat, group)]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "interwoven-fates.public-mating-pairs"
    pairs = (
        runtime.get(capability)(roster, owner.all_cats)
        if runtime is not None and capability in runtime.capabilities
        else {}
    )
    return text + " " + choose(RECEPTIONS[reaction(roster, len(pairs))])

CHANGES = {('birth_no_parents', 'gen'): [(0, 'c32e1ec46b7149c0991605a92f1e96b4ae1f5d3c022b1a8dd47297eaf0971c32', 'Your family is unknown. For now, the small paws of {insert} knead the bedding as you search for warmth.'), (1, 'ea4c95665766e8472a33d6ad72e2bab1f0086c68322d811cf45f063fc13877dc', 'With no parents beside {insert}, unfamiliar scents fill your nest. Your eyes remain closed as you nuzzle against the bedding.'), (2, 'e9d1ef64151e8ccce2e2a192755ba337d43e971ca7ecda024f273f8d6921d65a', 'No one knows where your parents are. {cap_insert} stir in your nest, tiny paws stretching out before you settle again.'), (3, 'c841ca129f0b9315cfdfa370f53a1a2c41e117c7863e56055dde0f577782b999', 'Your family is unknown. For now, the world of {insert} is small: the bedding beneath you, unfamiliar scents, and the need to keep warm.'), (4, 'c021d1d5d417921c1fdb9abcd294f4b641502e365adde56145d1f26c59e7ac2a', 'Your first moments are a blur of unfamiliar scents. With no known parents beside {insert}, your small mews call for warmth and care.')], ('birth_no_parents', 'clan'): [(0, '329b4af8c5043ca030466eb1f7d4a8b00f8bb17c73ffc01b69942ad2dd53da67', 'Found without any adult nearby, {insert} are brought to the Clan nursery. Your family is unknown, but a soft nest has been made for you.'), (1, 'dc84c7ba9e3b84fc77550fbf1a9c81ccd1a8a98f7c0dfe92a7925d56b4e46393', 'The cats who bring {insert} into camp do not know where you came from. In the nursery, warm fur and fresh bedding offer shelter from the unfamiliar world.'), (2, '6df23f60d5c46cde7700011771a902b1560eeedecfcd233a2a6040485bfd27f0', 'No one can identify the family of {insert}. For now, the nursery has a place for you, and a gentle tongue smooths your fur as you settle.'), (3, 'c98ad24039b8dc12d70ac65f79c5fd1f8769a852b39e76a560d5654a6bc40f24', 'When {insert} are found alone, there is no sign of your family. You are carried back to camp and tucked into a nest in the nursery.'), (4, '0f4236285559e618a574d314e1f1da38d8826a32fe924ba5ded11910c4be52e3', 'The nursery is quiet when {insert} are brought inside. Your tiny paws knead the bedding until a cat curls close enough to lend you warmth.'), (5, '3bc5958453e04fde74286a620d7879c2f1b2ebe991f9d799ca6f4967723d7e9d', 'The Clan does not know who your parents are. {cap_insert} settle into a nursery nest, comforted by warm fur and the soft rustle of moss.'), (6, '55523e72859029b55e063f8737caa2b1434bc5fa9c50ec9d49998c80327d1684', 'After being found on the territory, {insert} sleep in the Clan nursery. Your eyes are still closed as you nuzzle into the warmth beside you.'), (7, '45a798acb8e3dca522f489bb42b543e988d1b4f62693537f736f1c7259d38b36', 'No adult was with you when you were found. Now {insert} are tucked into the Clan nursery, cushioned by soft bedding.'), (8, '8573f68f93609b5f9fe758e504323d346e6b0e4837d204fa73a998083512a4ea', 'Found on the territory, {insert} are carried into the nursery. A cat curls around you, and your restless movements gradually ease.'), (9, '5493125c3a23916c88a63c28e8b0347e5d1df7fd6b9f2e0983a07ca2c9621b56', 'The circumstances that separated you from your family are unknown. {cap_insert} rest in the Clan nursery, sheltered by warm fur and a newly made nest.'), (10, '45d8f4a81effd32b41c7c63891347c97505d6e3189acbb39be3d59c86a0c3bd5', 'Once found alone on the territory, {insert} now sleep in the nursery. Your past is a mystery to the cats who brought you here.'), (11, '732662e48038721ff9b5fe66b5622162778a1bb719f2ab032616c07d63b2c53d', '{cap_insert} are found on the territory without an adult nearby. The cats who bring you into camp make a warm place for you in the nursery.'), (12, '86720392a917d8cd162ad0e9416aa6daf3cee26d5915ef6831136417b83c90f7', 'Questions about where {insert} came from follow you into camp. In the nursery, you nuzzle into the bedding, too young to understand the voices around you.'), (13, '1e8b40a421778a6777566354df499bbc60db2b71791b372403530dab5375cdd1', 'A patrol finds {insert} near the border, with no adult nearby. After finding no sign of your family, they carry you to camp. A kind cat curls around you in the nursery, lending you warmth as you fall asleep.')], ('birth_no_parents', 'rogue_group'): [(2, '4bd0ae8a820b61ce18cce5b502478bf7a559f78ff579b8cdd70bada93008b4a2', '{cap_insert} are found alone in the shelter of a Twoleg monster. With no adult nearby, members of the group carry you home and scrape together a soft nest. You drift to sleep among unfamiliar scents.')], ('birth_no_parents', 'loner_group'): [(2, '4bd0ae8a820b61ce18cce5b502478bf7a559f78ff579b8cdd70bada93008b4a2', '{cap_insert} are found alone in the shelter of a Twoleg monster. With no adult nearby, members of the group carry you home and scrape together a soft nest. You drift to sleep among unfamiliar scents.')], ('birth_no_parents', 'kittypet'): [(1, 'd309733b20865d43132565a23683ac2fdecb27ea089b7e3ea5115ea17144c1a9', 'A Twoleg carries {insert} away from a place filled with sharp, unfamiliar scents. At home, a soft blanket and gentle handling help you settle. Your eyes remain closed as you nuzzle into the folds.')], ('birth_one_adoptive_parent', 'gen'): [(0, '60df3ebd71ded9e0691771940aebb8a60112ac566e4e841259b7cc366dc189a5', 'm_c settles {insert} into a soft nest. Your adoptive {PRONOUN/m_c/parent} curls close, and the warmth of {PRONOUN/m_c/poss} fur helps you settle to sleep.'), (1, '4c558ad7d468e0be69370218bc4968c400a49c7232fd0917b41ba40033c8b66b', "Enveloped in m_c's warmth, {insert} nuzzle into {PRONOUN/m_c/poss} fur. Your new {PRONOUN/m_c/parent} stays close as your restless movements ease."), (3, 'd76b6f2fe60e6892d73b5dcd53a760e491b87b2d59ac495cadc46a18f6ba2330', 'Kitten mewls draw m_c to {insert}. Your flailing paws brush {PRONOUN/m_c/poss} fur as {PRONOUN/m_c/subject} {VERB/m_c/curl/curls} around you. Your adoptive {PRONOUN/m_c/parent} keeps you warm while you sleep.')], ('birth_one_adoptive_parent', 'clan'): [(0, 'fec4a0de30460ce44555b633f25bc7417f2001cf234ab8862cd70896cea7805b', 'In the nursery, m_c makes a soft nest for {insert}. Your adoptive {PRONOUN/m_c/parent} curls close, keeping you warm as you settle into your new home.'), (1, '341ea9a80fc9c033eb2950ae8684e0964ec04602fe44ef4d97b8f101d450a53e', "Quiet mews lead m_c to {insert}, sheltered beneath tree roots on c_n's territory. With no adult nearby, m_c carries you back to camp and decides to raise you. Soon you are tucked safely against {PRONOUN/m_c/poss} fur."), (2, '9b34b43f38738ccdf2feca2aedff442211752c0592392883c77d69986f3d3b33', '{cap_insert} wriggle sleepily in the nursery, tucked against your adoptive {PRONOUN/m_c/parent}, m_c. {PRONOUN/m_c/subject/CAP} {VERB/m_c/promise/promises} to care for you, then settles close enough to keep you warm.'), (3, 'f728e2b87b79daa3bd45b172a01310ec5b738d8a77213495562f8ae62214a0b6', "m_c finds {insert} alone on c_n's territory. After finding no sign of an adult, {PRONOUN/m_c/subject} {VERB/m_c/carry/carries} you to camp and decides to raise you. A soft nest and m_c's warm fur shelter you in the nursery."), (4, '5f6050806513ee00806f75bde07495eadb1d5a9b94974e9d73e610774bba53e0', 'Faint mews lead m_c to {insert} beneath a bush. No adult is nearby, so m_c carries you back to camp. By the time you fall asleep, {PRONOUN/m_c/subject} {VERB/m_c/have/has} made a nest for you and decided to become your {PRONOUN/m_c/parent}.')], ('birth_one_adoptive_parent', 'rogue_group'): [(0, 'dd27a4e7da8c46716e7cfb4365e0fb8ac4039f5dd1cc89be5a66f0bf14d43ce3', "Mewling for warmth, {insert} are found alone near the rogue group's territory. m_c carries you home and decides to raise you. For now, your adoptive {PRONOUN/m_c/parent}'s warm fur is enough to help you settle."), (2, '9b19f884bde865ffffa03a1a2472df0040a8ac50dde9ff94a738209f2e8572b1', "When m_c finds {insert} alone on the group's territory, m_c cannot leave you there. Now, sheltered in a den, you sleep beside your new {PRONOUN/m_c/parent}."), (3, '64a98988eee0c369b2649ba383f5cf81da656a0d01ef2f4297d41e80bd9cb3d0', 'm_c pauses beside {insert}, looking for any sign of an adult nearby. Finding none, {PRONOUN/m_c/subject} {VERB/m_c/carry/carries} you home and decides to raise you. Your mews quiet as you settle against {PRONOUN/m_c/poss} warm fur.')], ('birth_one_adoptive_parent', 'kittypet'): [(0, 'eefd8e2cfb57f891e47362912b543ad220911e35bd0fe9a3f090ccff232ef932', 'Some housefolk find {insert} outside without an adult nearby and carry you into their den. After gentle handling and a warm towel, you settle beside m_c, who soon begins grooming you as {PRONOUN/m_c/poss} own.'), (2, 'ee6fe9166938d0955194ca413cd0e68af7760e026b43b63787328930b59bf42c', 'm_c watches as the housefolk arrange a soft nest for {insert}. Once they step back, {PRONOUN/m_c/subject} {VERB/m_c/curl/curls} around you and begins grooming you. Your new {PRONOUN/m_c/parent} stays close while you sleep.'), (3, 'b5b497c31351d144eec01d3e1b64ffa0a60a8fbb0814b029ad8326b057207ea9', "Soft mews draw m_c to {insert} near the Twoleg den. {PRONOUN/m_c/subject/CAP} {VERB/m_c/carry/carries} you inside, where the housefolk make room for a nest. Soon you are asleep against your adoptive {PRONOUN/m_c/parent}'s fur.")], ('birth_two_adoptive_parents', 'gen'): [(0, 'b47783636dbf764a8ad00043e25fe22faa1bca9ec172bafe3f747e9e44283dac', 'With your eyes still closed, you nuzzle into the fur of m_c and r_c. They are not your birth parents, but their warmth shelters {insert} as you settle into their nest.'), (1, 'ff946bfd8c8b90e726f4b0d6862d3438f73513f4bb4714b4f019a4ff83bf11a1', 'Found without any known parents nearby, {insert} are taken in by m_c and r_c. They make a soft nest for you and stay close as you drift to sleep.'), (3, 'ee0f65bac513c2b2ba7515be7f42b525df5a6228d12d2e986bc92204ca905140', 'After finding {insert} alone, m_c and r_c decide to raise you. In their nest, gentle grooming and warm fur help you settle into your new home.'), (4, '6210afba443e568413a26a41969784a3f0b2eb74046da8449e864055d86670f4', 'Your birth family is unknown to m_c and r_c, but they have decided to adopt {insert}. They curl around you in a soft nest, sheltering you as you sleep.'), (5, 'a9d19772eaa1121134b0ba69fb7b62bc2e4f3375c4983245677894789efaae35', 'm_c draws you close while r_c licks the top of your head. Your new adoptive parents watch over {insert}, keeping you warm as your restless movements ease.'), (6, 'e59cb361c70b275b0a958cf554d5f9344d6762b187e50c53749b189e655232a9', 'While walking together, m_c and r_c hear the mews of {insert}. After finding no adult nearby, they carry you home and decide to raise you. Their warm fur surrounds you as you settle into the nest.'), (7, '811060da85c958f89334d9a100fa7428b4e3543b97dde75070cd83c8b00842e7', 'Though your birth family is unknown, {insert} have found shelter with m_c and r_c. Your adoptive parents gently groom you, then curl close enough to keep you warm.')], ('birth_two_adoptive_parents', 'clan'): [(0, '25ab719908016ab455c8c2f5d87fa3db3482127158cce138d477cad714727021', 'Your adoptive parents, m_c and r_c, settle {insert} into a nest in the nursery. Their warm fur surrounds you as you nuzzle close and drift to sleep.'), (1, '1bcf850b3cea2a4f4473a18fd5b287b646847fedf200d44d97f82e2867f23ae8', 'Your eyes remain closed as m_c and r_c groom {insert}. They have decided to adopt you, and the nursery holds a soft nest where your new family can settle together.'), (4, 'fe1895dc17a23d452fdb80bf62edeba6029cf0166d16f657dc27d7ebcd5a3662', 'm_c and r_c make room for {insert} in their nursery nest. Your birth family is unknown to them, but they have decided to raise you. Gentle grooming and warm fur help you settle.'), (5, 'a2a5b848f2ef9de74f8d22f90d2d242f3634d500517a547c827212f246c9d795', 'Insistent mews draw m_c and r_c to {insert}. When they find no adult nearby, they carry you to camp and decide to raise you. Soon you are tucked into a nursery nest beside your adoptive parents.')], ('birth_two_adoptive_parents', 'rogue_group'): [(1, '59616b84331dbeb78e994d47d5901480cd281fe84a0d8ddcbb4207840515b7fc', "Your origins may be unknown to m_c and r_c, but they have decided to become your parents. After finding {insert} alone near the group's territory, they make a nest for you and curl close to keep you warm."), (3, 'dd5816d38908959206a9f4254eb85929826b893809f1a260bc9669cdf0bfc228', "When m_c and r_c find {insert} without an adult nearby, they decide to raise you. Back at the group's home, they prepare a nest and settle around you, sheltering you while you sleep.")], ('birth_two_adoptive_parents', 'loner_group'): [(2, '30b482e332563773a9a60e617559e37fd970824a139414d32cac07a6ee72acaa', "m_c and r_c carry {insert} into the loner group's home. They have decided to adopt you and make a nest where you can rest. Their tails curl around you as you nuzzle into their fur.")], ('birth_two_adoptive_parents', 'kittypet'): [(3, 'e16a934ce5c0eb5700682de3bb51ce847f82c96793288b748def71c15843a0db', 'm_c and r_c find {insert} alone in the Twolegplace and carry you to their den. Once the housefolk have made a nest, the pair settle around you, beginning their life as your adoptive parents.')], ('birth_two_parents', 'gen'): [(0, '6875031cf0e29ce06602801fba460161a22305a1cf06bd8aa10542e532be791e', 'The warmth of m_c and r_c surrounds {insert}. Your parents gently groom you, then curl close enough for you to nuzzle into their fur. Your eyes are still closed, and this soft nest is your whole world for now.')], ('birth_two_parents', 'clan'): [(1, 'a573c8dae87437d18e9885a6322d5c5fe8670da8c6d9f185a75dd792bd9adb42', "A small new family rests in c_n's nursery. Your tiny paws knead the bedding as m_c and r_c curl around {insert}, keeping you warm."), (2, '88f3280ab20f5823aac489104905e5b03cec67dd950426b0e0ea5b77e00f1805', 'Your first hours in c_n pass in a blur of warmth and unfamiliar scents. With your eyes still closed, you nuzzle into the fur of m_c and r_c, who stay close to {insert}.'), (3, '05315269718e198fa0f3b70558948057366347a6378c016bf8ba9901489a53ad', 'm_c and r_c settle around {insert} in the nursery. Your eyes are still closed, but your tiny nose guides you toward the warmth of their fur. A gentle tongue smooths your head as you settle.'), (5, '717f85a74e1d0320f890462721f6bb3c6749dbede061e6092cdb3c52a849152b', 'Your life begins in the nursery, sheltered by m_c and r_c. As one of your parents gently grooms {insert}, a small mew escapes you before you nuzzle closer and settle to sleep.'), (7, '152e5184b18179e0f097c48d1dbf2ea5de81da0d21a21063e807fa6c754320e1', 'With your eyes still closed, you nuzzle toward the warmth of m_c and r_c. Your parents draw {insert} close and gently groom you, keeping you sheltered in the nursery nest.')], ('birth_one_parent', 'clan'): [(0, '19b1d832600ce948a3ab76ee410e706e682613b2e7ca8c2ebc0c088cbaf9e892', "Your first hours in c_n pass in a blur of warmth and unfamiliar scents. With your eyes still closed, you nuzzle into m_c's fur. Your {PRONOUN/m_c/parent} stays close to {insert}."), (2, '93502fde8bdd6a14d20566fc356bf34de0f625966f90a029b0d3cebee3b62945', "In the nursery, {insert} nuzzle toward m_c's warm fur. Your eyes remain closed as your {PRONOUN/m_c/parent} draws you closer and gently grooms you."), (9, '6d10190d97c45dcfb20a2ec35e0b09c5b661dbdb8b473a51dfd5a5e11ebe1e29', 'm_c curls around {insert} in the nursery. Raising you without another parent beside {PRONOUN/m_c/object} will bring challenges, but for now {PRONOUN/m_c/subject} {VERB/m_c/stay/stays} close, keeping you warm as you sleep.')], ('birth_one_parent', 'rogue_group'): [(1, 'df67e839a2311fb7ef14fa665f96d4a51ad548cf9a08b26b02d2718ef56a2526', "m_c carries {insert} into the rogue group's home. Once a place has been made for your family, your {PRONOUN/m_c/parent} settles around you in a soft nest.")], ('birth_one_parent', 'kittypet'): [(3, '2da24b2fb65d4decdf723e2cc225fddf691d23a0e787bf10f6b6d6b926bf4944', "{cap_insert} are born while m_c is away from the Twoleg den. Your {PRONOUN/m_c/parent} carries you home, where the housefolk make room for a nest. Soon you are tucked against m_c's warm fur.")], ('birth_one_parent_outsider', 'gen'): [(0, '6033a7c564c730b06707b2a65351e35808a8056daec331c867ba0646be011fa4', 'm_c carries {insert} onward, looking for a sheltered place to rest. Once a nest has been made, your {PRONOUN/m_c/parent} curls around you and gently grooms you.')], ('birth_one_parent_outsider', 'rogue_group'): [(0, '9d8d8c5541ecb86cc8e5d162a6fb50e379cde90c7acbecd0a8593c2f05d21755', "An unfamiliar cat, m_c, arrives at the rogue group's home carrying {insert}. Your family is given a place to rest, where m_c curls around you in a newly made nest."), (1, '3aa3c85dde6c0575933f2b70bbef50597b8bc059c5bfacbcf0b09c42a41bc0e1', 'm_c approaches the rogue group carrying {insert} and asks for shelter. When a place is offered, your {PRONOUN/m_c/parent} settles close to you in a soft nest.')], ('birth_one_parent_outsider', 'loner_group'): [(0, '9d8d8c5541ecb86cc8e5d162a6fb50e379cde90c7acbecd0a8593c2f05d21755', "An unfamiliar cat, m_c, arrives at the loner group's home carrying {insert}. Your family is given a place to rest, where m_c curls around you in a newly made nest.")], ('birth_one_parent_outsider', 'kittypet'): [(0, 'd92ddbc68e66df3c82216c98c6e2789c613f01d029993ed1ef24985f47deed0a', 'm_c reaches a Twoleg doorstep carrying {insert}. When the housefolk bring your family inside, they make a soft nest where m_c can settle close to you.'), (1, '72f925aa1d7613a2e2f6f454f6c68bf96b0e3d81942f786698edc89e008f3e3f', 'm_c carries {insert} through an open doorway into a Twoleg den. The surprised housefolk make room for your family, offering food to m_c and a soft nest where you can rest together.')], ('birth_two_parent_outsiders', 'rogue_group'): [(0, '42b6f233819789ced11977ba6446af3df7eb8f6916e424653a07fb173fca33ae', "m_c and r_c arrive at the rogue group's home carrying {insert}. Once a place has been offered, your parents settle close to you in a newly made nest.")], ('birth_two_parent_outsiders', 'loner_group'): [(0, '42b6f233819789ced11977ba6446af3df7eb8f6916e424653a07fb173fca33ae', "m_c and r_c arrive at the loner group's home carrying {insert}. Once a place has been offered, your parents settle close to you in a newly made nest."), (1, '1ce341e50cda325389d8b353f483c5d42b92ac471638ede307ee03f4853aec92', "m_c and r_c carry {insert} into the group's home. At last there is a sheltered place for your family to rest, and your parents settle around you in a soft nest.")], ('birth_two_parent_outsiders', 'kittypet'): [(0, '88fbf00dd205f1678413ad079980cb464b25b274b3854dbd98503b942e818913', 'm_c and r_c reach a Twoleg doorstep carrying {insert}. The housefolk bring your family inside and make a nest where you can rest together.')]}

from .border_patrol_cast import SECRET_MATES


# Some patrols share an ending. Check the opening and the choice too,
# so a new use of that line cannot start a fight at a Gathering.
_OPENINGS = {
    "gen_bord_allies_otherclankits1": "d4b78fba07e0d7d93b6c696906d9856a3304ccb83ea35277a4ffbcf4298042a1",
    "gen_bord_ambush_hostile_disaster1": "aadb3a0a245f1b2dd67e70ecaa597e4694c87802cdc907aab2ff8da8206e10ab",
    "gen_bord_ambush_hostile_disaster2": "6b4ad36136ad4d774f35993782dc44772e3af24339de0f0cfd34422d24c8cb8d",
    "gen_bord_appmission": "8e369edcf0c2c2fa7e5acd20f886f8d3f1f5668b24644a17b778fd91e01be731",
    "gen_bord_dislike2": "89cb0787b3d2c58ccc58205d94010d01658e89c917386cd598dd8b8b1a3526e2",
    "gen_bord_hostile_otherclanexile1": "45db76d515f2c255d188b419c81fc6e5e28c127fabc0f37831331d62ceb19eef",
    "gen_bord_hostile_otherclankits1": "9f229f60ab118cdc8e26cfe441931b5d88692dfd51f33a5abc41801d5c8231aa",
    "gen_bord_neutral_otherclankits1": "64df879ed9ac38d4f428f4e39b58452f05eb19f403d17f9950a802875becd3a8",
    "gen_bord_otherclan_hostile1": "8bb51c9232346721adc32275ac0326b81c4a51a28d4cff749e2f2511b4717c8d",
    "gen_bord_otherclan_hostile2": "8bb51c9232346721adc32275ac0326b81c4a51a28d4cff749e2f2511b4717c8d",
    "gen_bord_otherclanapp": "177e43f98808b9f9afc44a44eab4c1de86061370c3408b7c4be522ff28ec0017",
    "gen_bord_scent_hostile_dislikelocked1": "0dee5739dfc86c17bd7d279f0a8bf110cd26cd66d4e1d274cc637aa63319e6c3",
    "gen_med_borderherb1": "a3eb4cb596f1de5259eb7f0e9cf1128066437e78204be8f4512d1d8b573f2635",
    "gen_med_borderherb2": "a3eb4cb596f1de5259eb7f0e9cf1128066437e78204be8f4512d1d8b573f2635",
    "gen_med_borderherb3": "a3eb4cb596f1de5259eb7f0e9cf1128066437e78204be8f4512d1d8b573f2635",
}

_PRIVATE = {
    ("gen_bord_dislike2", "db780fd084e67bebf6e5cab71c94a30d2002edd0a7363fd17e744d22166a3ca2"),
    ("gen_bord_dislike2", "b1f1e424e95201c09d4256020cb6f0a810a74494edf34af52c4c182d1f72e8fa"),
    ("gen_bord_appmission", "6a0d660d1747479ee4d4982e0a76153cebd4b18fc03ce603ba3d0da7b5cda240"),
    ("gen_bord_appmission", "e97c3e7b716699f8398ec220e58c7ee39991f47474ff75d46518ff2f4a3ebb94"),
    ("gen_bord_appmission", "de9902238d1400abaea12eb406ee28323193faaea7d77692743560e6417e196a"),
    ("gen_bord_appmission", "c2bd983ec104ec7161a6fa4f6a3d35d6b39bc0c004a9ef887801409a59560d8d"),
    ("gen_med_borderherb2", "3883e2df798bebcbdd100c05210526a9c66f491a3d915fdb0f373178a4b72144"),
    ("gen_med_borderherb1", "3883e2df798bebcbdd100c05210526a9c66f491a3d915fdb0f373178a4b72144"),
    ("gen_med_borderherb3", "3883e2df798bebcbdd100c05210526a9c66f491a3d915fdb0f373178a4b72144"),
}

_TOPICS = {
    "clash": ("territory", "diplomacy"),
    "crossing": ("territory", "diplomacy"),
    "ambush": ("territory", "hazard", "diplomacy"),
    "rogue": ("territory", "hazard", "outsiders"),
    "kits": ("territory", "diplomacy"),
    "shelter": ("territory", "outsiders"),
    "herbs": ("resources", "diplomacy"),
    "quiet": (),
}

_ENDINGS = {
    "6dea404f69d3c0ce22b2e1e31947e05dc4a7a48398845750e8023a9ee15ca709": (
        ("gen_bord_otherclan_hostile1",),
        "proceed", False, "clash",
        "A cat from {clan} rushed the marks after a few insults. The other patrol called "
        "them back after the fight.",
    ),
    "3e5a88a03405e1b9b49b05dda1b38601f7ee2a51003e9d3ad0879b424c0d65e4": (
        ("gen_bord_otherclan_hostile1",),
        "proceed", False, "clash",
        "A cat from {clan} rushed the marks after a few insults. The other patrol called "
        "them back after the fight.",
    ),
    "35dbfda3abb4b3c03658321ac758bf6ff5ddff4bd80fc6cc6cc6b5d16df08e40": (
        ("gen_bord_otherclan_hostile1",),
        "antag", False, "clash",
        "Our patrol leader charged across the border. {clan} drove them back.",
    ),
    "9b5af6b22ae5b43556db47030dacf62ef1caaeb64258cee2810b1a805c6c3ae3": (
        ("gen_bord_otherclan_hostile2",),
        "antag", False, "clash",
        "Our patrol leader charged across the border. {clan} drove them back.",
    ),
    "ec4e490f4c2daa06598276450803e5f3c567484cab67dc702aa53bcd1ad9afcf": (
        ("gen_bord_otherclan_hostile1",),
        "antag", True, "clash",
        "Our patrol leader charged and {clan}'s patrol fell back.",
    ),
    "ddc6592fdc74a57923b1dc2cfc92202ebdd0a0008984cf2858182f9ad17dc928": (
        ("gen_bord_otherclan_hostile2",),
        "antag", True, "clash",
        "Our patrol leader charged and {clan}'s patrol fell back.",
    ),
    "105ef4e475b323113cf723ce45a1a3ed8f3b1494f9e87f807fc33208309ce13f": (
        ("gen_bord_otherclan_hostile2",),
        "proceed", False, "clash",
        "One of our cats rushed at a {clan} cat alone. The other patrol closed ranks and "
        "forced our cat back.",
    ),
    "f8643d4d2147fa96a7434b2e0e34fdd1af740e28304635663a99f45897a62273": (
        ("gen_bord_otherclan_hostile2",),
        "proceed", False, "clash",
        "One of our cats rushed at a {clan} cat alone and took a blow before getting away.",
    ),
    "3db43bb297a6b22d9d70ede97e1ed6c6b4423a356a1b306ae6b2627f2a24c0bb": (
        ("gen_bord_otherclan_hostile2",),
        "proceed", False, "clash",
        "A quarrel turned into a fight at the marks. {clan} called their cat back.",
    ),
    "bbddc66045e50561c2170e663d33bc375f9b773d89a4db59c2b1c54aed35b177": (
        ("gen_bord_otherclan_hostile2",),
        "proceed", False, "clash",
        "A quarrel turned into a fight at the marks. {clan} called their cat back.",
    ),
    "a42a73eb160d10107251307d921e317421e03909d408c6e31eb6163f64ad70c5": (
        ("gen_bord_ambush_hostile_disaster1",),
        "decline", None, "quiet",
        "The patrol came home to report faint scent marks along the border with {clan}.",
    ),
    "51e7f5586cc340ade13b2d4c3b9f986545dd642fc6632d92496010e797041838": (
        ("gen_bord_ambush_hostile_disaster2",),
        "decline", None, "quiet",
        "The patrol came home to report faint scent marks along the border with {clan}.",
    ),
    "0573e4f314058247582e72eb093a6bb956f65cd8bfeacd82a209d60a897c3a2c": (
        ("gen_bord_ambush_hostile_disaster1",),
        "proceed", True, "quiet",
        "The patrol renewed the marks on our side of the border with {clan}.",
    ),
    "7a2b71ccc034106c5a8b8c7fddfb797d2d091c7809499ebb6f715e26d790a1b2": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", True, "quiet",
        "The patrol renewed the marks on our side of the border with {clan}.",
    ),
    "35462a8fe86b9dda4129648a5918ea2c52223a00a5ce0aad5b3e30d573d5d9c4": (
        ("gen_bord_ambush_hostile_disaster1",),
        "proceed", True, "quiet",
        "Our patrol stopped to bask by the faint marks along the border with {clan}.",
    ),
    "2b2e3e94c94befdb4213dd9d2a73c1c58d3411a74f40213b98f10a9ceb64fba0": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", True, "quiet",
        "Our patrol stopped to bask by the faint marks along the border with {clan}.",
    ),
    "1a895e669078a2ec881f942e0d514af6bce651c6ea66fbdca32c47d19bc5256e": (
        ("gen_bord_ambush_hostile_disaster1",),
        "proceed", True, "crossing",
        "A cat from {clan} slipped out of cover and warned our cat away.",
    ),
    "d6eb893a6ab433f3d65df43c37cf10afe46f3d027cc24b2f83b99e29eba7d9da": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", True, "crossing",
        "Our patrol turned back as {clan}'s patrol came out of hiding. Both sides withdrew.",
    ),
    "2f5a60f26ad156f7ce95a42a8b9aa8ebe0e9d86d4d96909549fb31e19a7ff9a6": (
        ("gen_bord_ambush_hostile_disaster1",),
        "proceed", False, "ambush",
        "One of our cats stepped past the faint marks. A patrol from {clan} sprang out of "
        "hiding.",
    ),
    "539692c1c2c604f969f5fe60fd51d00f1a3188bd87723c07b0abee069e10bf8c": (
        ("gen_bord_ambush_hostile_disaster1",),
        "proceed", False, "ambush",
        "One of our cats stepped past the faint marks. A patrol from {clan} sprang out of "
        "hiding.",
    ),
    "98e184bd0db91dd9832d8948f71b6366574380d2a8ef7ffa25b85455fafae867": (
        ("gen_bord_ambush_hostile_disaster1",),
        "antag", False, "ambush",
        "Our patrol leader charged across the marks. A waiting patrol from {clan} cut off "
        "the way home.",
    ),
    "7635be98c087b31147dc5e0cd8318083b0dbbe01d5cb48064e37f39cac907673": (
        ("gen_bord_ambush_hostile_disaster2",),
        "antag", False, "ambush",
        "Our patrol leader charged across the marks. A waiting patrol from {clan} cut off "
        "the way home.",
    ),
    "b98dbf4cc727316c24eee201a0ad427d1c6edb4caaf63318f2f3620e05c8a27e": (
        (
            "gen_bord_ambush_hostile_disaster1",
            "gen_bord_ambush_hostile_disaster2",
        ),
        "antag", True, "ambush",
        "Our patrol leader charged across the marks. A cat from {clan} sprang out of cover, "
        "but our patrol leader escaped along a gully.",
    ),
    "294509892a111a0aade1670502f9326e20023b6af4bbb4100cafc3bd9482be46": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", False, "ambush",
        "A patrol from {clan} rushed across the faint scent marks and surrounded our "
        "patrol.",
    ),
    "12879919b5e49d4f72a1ea944151215086db8a22fccb71bff855306c2b55edd6": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", False, "ambush",
        "A patrol from {clan} rushed across the faint scent marks and surrounded our "
        "patrol.",
    ),
    "6cde9f47da42920a86a977af48d4a7b6d6c6a28f0277136e5a82769ac8919757": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", False, "ambush",
        "A patrol from {clan} rushed across the marks. Our cats fought their way home with "
        "bites and torn pelts.",
    ),
    "cadc8afeb84953b3f3c29f7d1e90a60c487cd94816e071b173e02528e713bb25": (
        ("gen_bord_ambush_hostile_disaster2",),
        "proceed", False, "ambush",
        "A patrol from {clan} rushed down from higher ground as our cats followed the faint "
        "marks.",
    ),
    "0ac4701b34efe0fd8de5c039e65e67e414a4503db571c28725586daa42f0befd": (
        ("gen_bord_dislike2",),
        "proceed", True, "clash",
        "Two {clan} cats attacked. Our cats stood back to back and held the border until "
        "the attackers withdrew.",
    ),
    "9c7932772b308f84ce6e2e03cc3e8c74332582029d33050815b4aa34134039c9": (
        ("gen_bord_dislike2",),
        "proceed", False, "rogue",
        "A rogue attacked. Our patrol leader drove the rogue off and dragged an injured "
        "Clanmate home.",
    ),
    "c10ce76d1ab4a177e08f1231842f834506cccc8c8637cc1057a80cdf7d1df123": (
        ("gen_bord_dislike2",),
        "proceed", False, "rogue",
        "A rogue caught our patrol by surprise. One of our cats fled.",
    ),
    "f6e1a18c02e0d7f74e4cc03cf06100c73382d43024c0e63cf1410c5b57380057": (
        ("gen_bord_dislike2",),
        "proceed", False, "clash",
        "Two {clan} cats attacked and cut off our patrol leader's retreat.",
    ),
    "b499b2f976f54131333c719cb62a5eb5871cd7aaa6424c76c62fb3a47a2c1974": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "proceed", True, "clash",
        "Our patrol leader knocked a {clan} warrior away before they could hurt a Clanmate.",
    ),
    "685de3cfc868da4e730bef40b3323a959b920e5dddf381391414a64e532408c7": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "proceed", True, "clash",
        "Our cats held their ground when {clan} rushed the trail. The other patrol "
        "withdrew.",
    ),
    "ce28f08710449ee4e2d53f7dbf92a3637001b115e2ce707074c5939e4a0d06cf": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "proceed", False, "clash",
        "Two warriors from {clan} cornered one of our cats at the border.",
    ),
    "0cfbac38ff68722a5ffe1448e86f2360b0769387ff39b3be76cce0ba96d3e166": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "proceed", False, "clash",
        "Two warriors from {clan} cornered one of our cats. Our cat fought free and limped "
        "back across the marks.",
    ),
    "570e7cad9094d8daea5b55f55047e3aa3ce7396db3481984ffea50a537b56bc3": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "antag", False, "clash",
        "Our patrol broke cover too soon and {clan} drove our cats back.",
    ),
    "67cd997900642566f4f502c458fe5efa85de852c5b719d7a52ee474a322cac78": (
        ("gen_bord_scent_hostile_dislikelocked1",),
        "antag", True, "clash",
        "Our cats drove a patrol from {clan} back across the marks.",
    ),
    "0cfe9a8d0a7ffae0025b10bed22927ffde04f5cc13b0a12111e898fdd1a399b3": (
        ("gen_bord_appmission",),
        "proceed", False, "crossing",
        "Our patrol leader admitted sending an apprentice across the border. A cat from "
        "{clan} watched them both cross back.",
    ),
    "448920ea3661e205258acb95aaa3c720a68429bdbc9969d11e104889553bf6c6": (
        ("gen_bord_appmission",),
        "proceed", False, "crossing",
        "One of our cats sent an apprentice across the border for prey. A cat from {clan} "
        "caught and wounded the apprentice.",
    ),
    "6922f490fefac0172a40c20e30c13a41a7c2bf47105d85d653d18cb0c084468c": (
        ("gen_bord_otherclanapp",),
        "antag", True, "crossing",
        "Our apprentice left a scent mark on {clan}'s side of the boundary.",
    ),
    "9901d0bd06237aa9d60b5df2001c6ee403a24e352fe9f52901934657ea12dc42": (
        ("gen_bord_otherclanapp",),
        "antag", False, "clash",
        "An apprentice from {clan} crossed the border. Both patrols had to pull the "
        "apprentices apart.",
    ),
    "f51467f946510cc9f06afd84a6a8dbaebf2dc1bc28cf9805b67010e7122070ee": (
        ("gen_bord_otherclanapp",),
        "antag", False, "clash",
        "An argument between apprentices drew both patrols into a fight. {clan} called "
        "their cats back.",
    ),
    "769b18e2b59a3f22d55b1b2ac68e3e6efad6e46b2f771aa434b450f30ecea941": (
        ("gen_bord_otherclanapp",),
        "antag", False, "clash",
        "An argument between apprentices drew both patrols into a fight. {clan} called "
        "their cats back.",
    ),
    "d9d611bdbe60a95faae8663f51be7131f6b91d584bfd35ca2c8e89bba8129533": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "proceed", True, "kits",
        "Our patrol stayed with two kits from {clan} until a Clanmate came for them.",
    ),
    "b9e86e833522390b74ad07da47b74aa54f2e6c2c39f357422b2a9d3481512ca4": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "proceed", True, "kits",
        "Our patrol walked two kits from {clan} home. A Clanmate met them at the bend in "
        "the path.",
    ),
    "de4d21ce8cd8de2c3b0b293ae7f965d469ccf5f7f4f5d30a672b35323788479d": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "proceed", True, "kits",
        "One of our cats gave two kits a ride on their back. A cat from {clan} found the "
        "kits safe and laughing.",
    ),
    "87fe70f8687df56966cc37ff79e215cab36cc53a08e5f3270791e93acdf9e4e0": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "proceed", True, "kits",
        "Our patrol called across the marks for help. A cat from {clan} took both kits "
        "home.",
    ),
    "c35dae1e5e1da64cae255fa719425c88fa65ff6df5b3881991df23e4fc647737": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "proceed", False, "kits",
        "A cat from {clan} attacked while our patrol tried to coax two kits home. Our "
        "patrol withdrew.",
    ),
    "01714e65e60ddae6294d6affa876c136c6c0f27bf2ed1da40e48ee41463c064c": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "antag", False, "kits",
        "Our patrol tried to lead two kits away. A cat from {clan} blocked the path and "
        "called the kits back.",
    ),
    "dfa8f28b07210afc7c0b4fd020b8912fe98e58248056339be3f1708bde494b7e": (
        ("gen_bord_hostile_otherclankits1",),
        "antag", False, "kits",
        "A cat from {clan} struck one of ours while shielding two kits. Both kits ran to "
        "their Clanmate.",
    ),
    "3fd760a490c897ac41936fdb706115c24d5c2d3c407b17766203aaf6f878c365": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "antag", True, "kits",
        "Our patrol crossed into {clan}'s territory and attacked two kits. Both lay still "
        "when a Clanmate reached them.",
    ),
    "d92d609887d7d6bf5266ed089c8b7c3d55f1caddbabad2bbb7cc80a307e21430": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_hostile_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "antag", True, "kits",
        "Our patrol took two kits from {clan} toward our camp even as a Clanmate called "
        "them back.",
    ),
    "e84ffca990238c5bfa47260cb879fe6abb6bb2edada77c9bf99c603ccd01ef6d": (
        (
            "gen_bord_allies_otherclankits1",
            "gen_bord_neutral_otherclankits1",
        ),
        "antag", True, "kits",
        "Our patrol took two kits from {clan} toward our camp even as a Clanmate called "
        "them back.",
    ),
    "53600883c58feaf144a5156e0db2dd512be3fff50fa2c363a5614f1caf5a3dee": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", True, "shelter",
        "Our leader offered an exile from {clan} a home.",
    ),
    "075d4d5ca157db377068255b832cbc67afc566ea7824b159fc21f0a1788f597d": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", True, "shelter",
        "Our leader offered an exile from {clan} a home.",
    ),
    "03ff73aea670ee29838200e10386c9107c02b74a06be450e89c867937e5c0479": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", True, "shelter",
        "Our leader made room in the nursery for an exile from {clan} and their kits.",
    ),
    "d070fda0571daf8ff081062897e019e26615e9d60a39f6a60311fc8be80593b4": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", True, "shelter",
        "An exile from {clan} asked to join us. Our patrol leader agreed to take the "
        "request back to camp.",
    ),
    "30b22217610523cb2ca63a8a475815d00e7fec84ae79136ed8540ed5d029a792": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", True, "shelter",
        "Our patrol stood guard while an exile from {clan} and their kits rested, then "
        "showed them a dry spot beyond the marks.",
    ),
    "e4c658c2e9795e841a11aba7cd189d9747b0b4dcbbb796daab4e26a9320f2db8": (
        ("gen_bord_hostile_otherclanexile1",),
        "proceed", False, "shelter",
        "An exile from {clan} lashed out when cornered and slipped through the thorns.",
    ),
    "496188009005eefd27f633babf4ab0df06f38dc9bc61ca1365f636654ba10322": (
        ("gen_bord_hostile_otherclanexile1",),
        "antag", False, "shelter",
        "Our patrol leader tried to drive off an exile from {clan}. The exile struck back "
        "and got away.",
    ),
    "cce1ae2aa76d805f83f987b9d053de0401a49ed6fe007d34e904b334b8650e7e": (
        ("gen_bord_hostile_otherclanexile1",),
        "antag", False, "shelter",
        "Our patrol leader tried to drive off an exile from {clan}. The exile struck back "
        "and got away.",
    ),
    "9e0e27c4d7d38dc09bb2458e4e5c510c64cf37dc5b71a7b38b04cc7b0952b54a": (
        ("gen_bord_hostile_otherclanexile1",),
        "antag", True, "shelter",
        "Our patrol drove an exile from {clan} past the marks and into the briars.",
    ),
    "a873a3d25a11ce01ec1a72328244a8e80b547837c64931379ffbf15d8a2aa0a9": (
        ("gen_bord_hostile_otherclanexile1",),
        "antag", True, "shelter",
        "Our patrol leader cornered an exile from {clan} by the brambles. The exile fought "
        "to get free.",
    ),
    "129fe911f4e04cebc8d7138ffec29bc13cf3c8071846cec057028b1f27d3849a": (
        (
            "gen_med_borderherb1",
            "gen_med_borderherb2",
        ),
        "proceed", True, "herbs",
        "{clan}'s medicine cat showed our patrol where to find the ripest raspberries.",
    ),
    "d3e135ea519337e925904bfa76a448dc61633914fb4673b5933fff45181d6db0": (
        (
            "gen_med_borderherb1",
            "gen_med_borderherb2",
            "gen_med_borderherb3",
        ),
        "proceed", True, "herbs",
        "A cat from {clan} let our patrol pick a few raspberries after we agreed to leave "
        "most of the patch alone.",
    ),
    "143e8300c7fd0b0c501ffb2bdf3e28e9ea1696194eabea265ddfe39e4eb5605e": (
        ("gen_med_borderherb1",),
        "proceed", False, "herbs",
        "{clan} needed the berries for their medicine cat. Our patrol left the patch alone.",
    ),
    "2bc364e273d59d8e3109c8ad83b04d25d77fbddbf869ec8407cc469d538ec89d": (
        (
            "gen_med_borderherb2",
            "gen_med_borderherb3",
        ),
        "proceed", False, "herbs",
        "A cat from {clan} refused our request for raspberries. Our patrol backed away.",
    ),
    "cbee6d67a7d5585c3a57e27b407dc404e9977cdab874edfe808076e3ee18e258": (
        (
            "gen_med_borderherb2",
            "gen_med_borderherb3",
        ),
        "proceed", False, "clash",
        "A cat from {clan} struck one of our cats at the raspberry patch. Our cat scrambled "
        "back across the line.",
    ),
    "e0c175397945326c7e77a6b64c482f2f6b17fb2cb0f6f571fef897b89f52f26c": (
        ("gen_med_borderherb3",),
        "proceed", True, "herbs",
        "A cat from {clan} asked us to leave their berries alone and pointed out a "
        "raspberry thicket on our side.",
    ),
    "5ead591dc9fbeb7c2d480d07646a31c365017b9fb33b828354604c124e28d873": (
        (
            "gen_med_borderherb1",
            "gen_med_borderherb2",
            "gen_med_borderherb3",
        ),
        "decline", None, "quiet",
        "Our patrol left the raspberries on {clan}'s side of the border.",
    ),
}


_FAR_BORDER = {
    "pln_bord_greenleaf_longdistancemarking_group1": (
        "f917dcd98a334d856646308dbce48be9a626486bdcabd01ef18b32d5ba4e6c18",
        {
            "e3957bca0a0d80afc2adc4a73323e5510e4ea9194e999aa8e5549ceb0c65b66c": (True, "seed"),
            "9fb22e5293c6a469952a50bb50088d2e62584437a1784965e9a0118e7637e9d5": (True, "covered"),
            "a608115c457daf5e10281f5cce16fac411308d6e62ebc340ad62acdc68f4a6bb": (False, "limp"),
            "7590cf75e6b68b1aca63a127edda6de63742f7b824da03083d8d5b63b9ffd73b": (False, "heat"),
            "b8be4f811abede8e0cad4c69842cbe82fbe236db22ed96dc33d2335cf6f9d4f9": (False, "hot"),
        },
    ),
    "pln_bord_leafbare_longdistancemarking_group1": (
        "957dadccad4c146b068ca1c4a303ac078b83f7a3d8bb2aa9c2b89a3fa8394443",
        {
            "46b4122fedf0737d314034a5f5cec8013778a436380441433294612a2b054bce": (True, "snow"),
            "2703337b566287cc78c97e67c6a3f070cc0dfa83caf7fce107c207c569703dfa": (True, "covered"),
            "ec920c5e2964b4e7976fabf6ecac986d7f968d838c4fb7613246557642f698cb": (True, "cold"),
            "a608115c457daf5e10281f5cce16fac411308d6e62ebc340ad62acdc68f4a6bb": (False, "limp"),
            "d8cb598b009bbd1707300190501b5e7f71f5a34d12006530303b3e505da9ef63": (False, "cold"),
        },
    ),
    "pln_bord_leaffall_longdistancemarking_group1": (
        "0035ea58a650cc1f7667582a891d4a5956a0adb0d94b03e20e9e22f4f8b8b130",
        {
            "8e92817cda716cee4d3e5ecd91e95af698b000c2c56fe059f694dbcce6b7bcc0": (True, "birds"),
            "0e37a6b35a3c70e65a517814d45a263e251b676190aab88877f85491ee73f58f": (True, "covered"),
            "18c8998b672b865a12daec913269a437e9ae702c6c2734efb7400409779c9672": (True, "covered"),
            "a608115c457daf5e10281f5cce16fac411308d6e62ebc340ad62acdc68f4a6bb": (False, "limp"),
        },
    ),
    "pln_bord_newleaf_longdistancemarking_group1": (
        "c4fd5c124284aea8492a93062fa0cdea53c5804838eadea9f8524367113581da",
        {
            "5299855884e3df391cf423dd66d636a1adb83f09dae3b811942a1c9d1644f1de": (True, "fresh_grass"),
            "5ec3eba4ea5dd4962064406c9da71b5e429aa185fc178a4d372437692dfa58a9": (True, "covered"),
            "18c8998b672b865a12daec913269a437e9ae702c6c2734efb7400409779c9672": (True, "covered"),
            "a608115c457daf5e10281f5cce16fac411308d6e62ebc340ad62acdc68f4a6bb": (False, "limp"),
        },
    ),
}
_FAR_STORIES = {
    "fresh_grass": "New grass is coming up along the far border. It might be worth hunting there.",
    "seed": "The grass has gone to seed near the far border. It could draw prey. Part of the border still needs marking.",
    "birds": "The patrol spotted a flock of birds feeding on seeds along the far border.",
    "snow": "The patrol picked up a faint trace of prey where the grass pokes through the snow.",
    "covered": "The patrol made it all the way along the far border.",
    "heat": "The patrol covered the whole border, but several cats came back sick from the heat.",
    "limp": "One cat started limping, so the patrol turned back short of the far border.",
    "cold": "The patrol turned back early to get out of the cold. Part of the route still needs checking.",
    "hot": "The heat forced the patrol to turn back. Part of the route still needs checking.",
}
HUNTING_SIGNS = ("fresh_grass", "seed", "birds", "snow")
UNFINISHED = ("seed", "limp", "cold", "hot")
COVERED = ("covered", "heat")


def far_border(row):
    if not isinstance(row.get("patrol_id"), str) or not isinstance(row.get("source_contract"), str):
        return None
    event = _FAR_BORDER.get(row["patrol_id"])
    if (
        not event or row.get("intro_contract") != event[0]
        or row.get("path") != "proceed" or not row.get("public")
        or "border" not in row.get("patrol_types", ())
        or not 2 <= len(row.get("participants", ())) <= 6
        or row.get("public_outcome") or row.get("fallen")
    ):
        return None
    ending = event[1].get(row.get("source_contract"))
    if ending and row.get("success") is ending[0]:
        return ending[1]
    return None


def private(row):
    # Older journals can have public=True even for a secret visit.
    event = row.get("patrol_id")
    return event == SECRET_MATES or (event, row.get("source_contract")) in _PRIVATE


def account(row):
    if row.get("witnesses") and (finding := far_border(row)):
        topics = ("territory", "resources") if finding in HUNTING_SIGNS else ()
        return topics, _FAR_STORIES[finding]
    ending = _ENDINGS.get(row.get("source_contract"))
    if not ending or not row.get("public") or not row.get("witnesses"):
        return None
    events, path, success, kind, story = ending
    event = row["patrol_id"]
    if (
        event not in events
        or row.get("intro_contract") != _OPENINGS[event]
        or row["path"] != path
        or (path != "decline" and row["success"] is not success)
    ):
        return None

    neighbor = row.get("neighbor")
    clan = (
        neighbor["name"].removesuffix("Clan") + "Clan"
        if neighbor and neighbor["group"] != row["group"]
        else "the neighboring Clan"
    )
    account = story.format(clan=clan)
    fallen = row.get("fallen", ())
    if fallen:
        from .patrol_accounts import names

        cats = [cat for cat in row["participants"] if cat["id"] in fallen]
        account += " " + names(cats) + " died."
    return _TOPICS[kind], account

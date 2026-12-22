import random
import re
from types import SimpleNamespace

from . import leader_den_delegates as delegates
from .clan_relations import FOUNDING_GROUP, change, groups, score
from .hearing_jurisdiction import member, official
from .object_graph import Graph
from .population_transaction import creating
from .services import foreign_population, optional_callback


_TEMPLATES = {
    "insult": (
        "709c768a014efb1071b1",
        "58ab6dc66a3153556eab",
        "9d5828d5aab51b023047",
        "890ff9b2ad08c3c776c7",
        "6bb538e2aaeb2623a966",
        "d5cda33c99e4925cea96",
        "fb21b43bf946e3bd6614",
        "6d65e08c7834f91f6255",
        "afa3712e9f8d7bdd386f",
        "f31200878482ad1bacc2",
        "b960306940a5b4b20855",
        "cac0f56fe93fc759e149",
        "14e93410cbe1ef529f22",
        "4363dce38bd7aa31bf40",
        "3a7c7f090628343eddaa",
        "b8fb4f697f49f17a4e98",
        "1a4229eb86da2b751cc6",
        "ab35e4d4177c202ec0c2",
    ),
    "snub": (
        "1d4f465cfcc606d8f2dc",
        "e92d18475a10223a5095",
        "a5d3cbaaf4559e968278",
        "17c0415f00d29254f85f",
        "27bb6eeb670b405d2b7a",
        "5bc32f07bf6e2becb87c",
        "f5f4651096aa4b5850d7",
        "cdb22c83530229aca25f",
        "e321404d81ba76ab6fac",
        "f1a743454640a60cc202",
        "dc4b4c1cc21e1826a2f7",
    ),
    "dismissive": (
        "501c6ef733efc00f90f8",
        "09820dc77873f005c85e",
        "290126c4bf033fc449ad",
        "69fe5e870af3cfd3c228",
        "a6392885aa765aff47d1",
        "ab00f4da56d5f3b3af16",
        "edf673ae4b0354f31ae1",
        "0ad8375f263a85602c1a",
        "d793bf02eead31cfaa0e",
        "1c594d9aaf6aeb075355",
        "7067f1573cd391ccefee",
        "564eff74b5516d1d5af1",
        "c720f7f40f54e7b872ec",
        "1a6fe6980fef5033a680",
        "39827007f2b71b496462",
        "1664c71edfc383b9fd42",
        "849f10038324347d2986",
        "3f366be0fd67ae3fa065",
        "a98210456e859229d399",
        "c9255488996a819edcdb",
        "a89642142e09273b0c16",
        "5ead635eee00c4334c4a",
        "b8a628644ed5d4f8fae4",
    ),
    "betrayal": (
        "1f3394951c5582fbe4cf",
        "7a0c4aa3d6a9e01462a3",
        "fde80e6b4f098fa486b7",
    ),
    "hostility": (
        "fc513a49d3fdfab7dbbd",
        "34dc90297b715b46e957",
        "5842c7a6171ff24e057d",
        "a10e8bbea4c475e50d2c",
        "c289958ca790410fa537",
        "ee369e36d3bfde213197",
        "87b25d6eb6a6bd1ca264",
        "e3f960412426c42b33ab",
        "1a05d06d2083c55920d6",
        "e62eef019c414b49b5a7",
        "82035d3404e756e91dd4",
        "4b6ba5f3a70154978873",
        "c9d4189cc9c8ec5890d8",
        "e9e63540b7cd5ccb0c3b",
    ),
    "suspicion": (
        "e7fd4b968868ad096234",
        "716a7ab0de6b766e0494",
        "574bddfa0449ac959b27",
        "82c9b34897f93e75d9a1",
        "ce9d1e639e9fe17c6855",
        "25817a9de74d34bd2c39",
        "fc91b8e6748440b4d336",
        "c48770ff3490a4bdee3d",
        "34a4da52c476b6df6c12",
        "56619f0e1585bb752785",
        "687f3051ca7d1369111a",
        "a2a7ae309fd9c5e0bed8",
        "8c9692cefe825190f1f8",
        "6db1fd73a0c65b09a71c",
        "2aff004bf5e9b6c30bab",
        "79b5b45f4251d7498ad1",
        "8dba72dc78b19c71171b",
        "a09d807588b15e42bc97",
        "56699683824f79d0d91e",
        "7ca20e869fbb97c4ac8f",
    ),
    "cruelty": (
        "f270cfaebe14430f3da1",
        "6ac539ff7cbe5763321b",
        "9e614b16572521876ebf",
        "ed3210bc1cc950c60ba3",
        "e93549dfb2a46a805f14",
        "b0d3856d720b1ce34d34",
        "e80d29f4ac07f0e268d2",
        "bb0eaf15bcbb6a1ed5a9",
        "3c72f5df4e8350795dd3",
        "bab1627ebf58d2838737",
        "92886a4d6906b8da02ae",
        "85d8a6ef8ea5b7ba9cfc",
    ),
    "awkward_hurt": (
        "c0b9bff8c0bde0ba536d",
        "3031f9da7ebcf59c3201",
        "238f1b1eb38886f5fd4b",
        "b6e7af053907a99e8028",
        "6752daa68ed9fa510e47",
    ),
    "humor_misfire": (
        "e2d32b1c78cc355f6662",
        "2a1ac00174ac94cea636",
        "d3aeb1a8c3d8782875ee",
    ),
    "courtesy_misfire": (
        "2140783d02b558d45725",
        "e356f9c028f97e29bff1",
        "927337c5e93eb1e944f9",
    ),
    "approval_misfire": (
        "e0f45d6b3f9a68f3283c",
        "8d5dd19b8e392443d205",
        "fbc751967a40eaef792b",
        "cf491c2eec04632f8502",
    ),
    "advice_misfire": (
        "a26eb29585ba49f25337",
        "127d7c28ce1c8412b426",
        "861df4201e107b346d96",
    ),
    "disarmed": ("f184e4d35df2ec58140a",),
    "embarrassment": (
        "ca89eb686c1e06232801",
        "e1ff2f0273b32ae5e106",
        "fe0fe4689cff209a7505",
        "e5b3f3052e85b8cebf4d",
        "e2b2e6ddef6b54b372cf",
        "f0e1350a72b8b9a88836",
        "5eac71e23d148cae90d1",
        "acbca4b69f2006c788dc",
    ),
    "praise": (
        "f6f6f2f20204ad93fd66",
        "f7eaa7d2c7e4126bd644",
        "f39e2d70789c5ae73ef4",
        "4b7bd6dc21940fc29d0b",
        "07e858ca15d40cf548fc",
        "2d1fce50b0ae169d75be",
        "131c217f084b9c23c024",
        "4def3af3daeef8ac109b",
        "7bcacb8b8a6e65ab8422",
        "46646d58790d46bacf23",
        "b678491f3b198951bc33",
        "366c97bf0855eb93224f",
        "e50d22a0e37adc1837aa",
        "055a3c03c55486f81b54",
        "140c6ef8df7d24ea22b6",
        "cf63825539f88a75401e",
    ),
    "fellowship": (
        "d94c575a272f91948faf",
        "7ba39dd5a6a6f129ae7d",
        "2b1272929da62ee8d591",
        "462e8ea5cf34faab2694",
        "7485c44e6e545afb344e",
        "1e6039012c2cf224e035",
        "c2cc29aa43633245d601",
        "9fb95b750de63ce952bb",
        "1fa423da45529ff409a5",
        "fb4d26f5e6d2e544afa3",
        "4ba35e3ee2a48b762189",
    ),
    "support": (
        "186742f7989729d8c12e",
        "b498eaf28bf9bae5e2b2",
        "f957cfb86aea8df43d53",
        "6faf3759059e86f8d92a",
        "bd0cb8052bdee2c81c0c",
        "27bee1e05fcda9931db5",
        "6b6e3b8b8387ffded2e0",
    ),
    "approval": (
        "0865ed252a3347203465",
        "6eb3a5ae38aae2024a83",
        "16c5c55d894bf6e9470a",
        "c448c16c6f5fdae57111",
        "23be2d1c5eda2c575a54",
        "96ec7f4a4235e1c43b5b",
        "6e22ebeed8659d0bb732",
        "844f7a6537012df46b02",
    ),
    "advice": (
        "3a6be2242af98346d60b",
        "1d6cbb34dc17417c5932",
        "b2b9c72614ba65bf2944",
        "62cba51aa5cac8a8fd79",
        "6db629d3bb0b20554df2",
        "e50b2fbfc186fa821ade",
    ),
    "scheme": (
        "f7b96a8ce29cc453de34",
        "03602148c5748d39609e",
        "eaf2a9c5beea33f65302",
        "eb80c75fee0f3a4412de",
        "67861afbb61f0568846f",
    ),
    "gratitude": (
        "c38687f5a02c64d58d9b",
        "782034b94d35e20aede3",
    ),
    "help_received": (
        "eb245f7ac1f6640c20dc",
        "ecfa957ab5f637d856ef",
        "05772dee1205b41d3fdf",
    ),
    "defense": (
        "65ebb44243dc05d2125c",
        "52945d9091663bf8c25d",
        "cc36ae28e7540addc5af",
        "864a406eb67caca895ac",
        "46ea31b085a8bad69fc8",
    ),
    "irritation": (
        "cfd272c8058896904f9b",
        "28ab5fb4ffa7c9261c50",
        "1479f9b301cc0fb2fd7e",
        "ab49994096fd005a5b3e",
        "07a8bb4af35f06fbab4d",
        "c68b3df5d7aa5aa5b776",
        "3103b44ed6d17ef02be4",
        "a3e73eb8be9deeea3648",
        "1c0967cb6056d102c53c",
        "22fa5257845d3552b026",
        "b907d27f861defee9473",
        "5f28a66e11cd0b254e98",
        "805f63086d47bc610a86",
        "41d5a8ea0e7afde59217",
        "42454925c574c2f342ad",
        "9fa7d337a3e77fb1845f",
        "6828e60200740f794b00",
    ),
    "unwanted_help": (
        "76b7176f01067168dd69",
        "37251c5bb08029b2c463",
        "e9f69ff97ab1568ea591",
        "2f378c5e5a137c9f71f8",
    ),
    "rebuffed": (
        "37c0ebced6caaf796a5b",
        "91ebed8bc9bd79a5df38",
        "d8fe31bfd77046cd486a",
        "a1ba476700407185eb11",
        "6382921fc0ee47b92d02",
        "e1ee5d0b521ddda6439d",
        "6d99b7fa3858d4e45959",
        "e7eb28f301914fda1d93",
        "faf41e4e880675733803",
        "a52b8e964ce00a357b5b",
        "c6ce6492d773af41222d",
        "2595da62c223f7cec23f",
        "9ed6d132ec0a9b2ba997",
    ),
    "accusation": (
        "35c13ce421a4173a4319",
        "168eaaea55f3dd2df10e",
    ),
    "intimidation": ("6619bc1694595c352a43",),
    "public_rebuff": (
        "16a32853ccac80536000",
        "8fae25f5f8e7d47abd7b",
        "9bae969926a63da4c1de",
        "afb22f73c23a631e5ab5",
        "e562ad19f8fc66b6e573",
        "d140d59504892b962679",
        "fb06f5f4073e5ac454a9",
        "319172ef419ad2218ad8",
    ),
    "courtesy": (
        "b66a74e43d22f38061e5",
        "dc832f8ec5a235635acc",
        "68c54dfaad0d7d4115d7",
        "bee957ed44432079d4d4",
        "cd4c6c55a9723214c9cc",
        "da09feb638aec48fadb6",
        "6ac5b2bd9e7d3d94c0a9",
        "4c5a62470d8f59265baf",
    ),
    "approval_given": ("a2212e30d36c809c0595",),
    "guarded_gratitude": ("a09b432afc61496b8bca",),
    "rescue": ("fff66f0137402de637dd",),
    "consolation": (
        "01542948c48f59f38f03",
        "5f7e9f85c2456f82b457",
        "9fa682d029b821e5ea04",
        "f02e9852caaa13ec618a",
    ),
    "intimidating_respect": (
        "2f457bdeeb802fc44e74",
        "2913cd3cbe0ba78f81e7",
        "875591092bd52df1522e",
        "49f5c0e98067478d0573",
    ),
    "confidence": ("f4ba10965e993206e1b8",),
    "rapport": ("ef341ec0924f1889cd83",),
    "grudging_respect": ("8d6c2877180f7464a8e7",),
    "welcome": ("94034ed4a136c3540460",),
    "confusion": (
        "5f9fa48d63aa74e76721",
        "2b31e382e1f6572bde1e",
        "621e09dc84d889cfa8ec",
    ),
    "quarrel": (
        "22869e3e74ceb217201e",
        "4465d5bca51b193a57ed",
        "7729f662862e22cc4344",
        "676a7a122eaadb3bd8c3",
        "5528cf03321dade36654",
        "f7a32c1445109242c4ca",
        "1cf3730833789488b7ca",
        "11e1dab8204d2bd7cf4c",
    ),
    "menace": (
        "adce40560fcff69150a2",
        "311eddd5fcbb0fd4810f",
        "699295ebc5c82800f90f",
        "0b91738b896bf2a58f47",
        "5afb11e635ac59e4967f",
        "8fbf1c36e9fb12022f99",
        "cf7a1a5f5c3583598c98",
    ),
    "public_shame": ("d217c6ddc9b72938e365",),
    "evasion": (
        "168037f8b5fb51244c44",
        "da05eba49b55376ae6c3",
    ),
    "broken_truce": ("72bef5c1e2dab775d63d",),
    "cruel_threat": ("1e88722e99802138b453",),
    "understanding": ("24498155498c18719634",),
    "weariness": (
        "c46f140b38e4e99c475a",
        "0a0efc0439af121d6107",
    ),
    "dark_rift": ("3b717b9963eeac5849cd",),
    "accord": (
        "975a383a27efc84fbe49",
        "f9199950e62f0efcba0c",
    ),
    "restraint": (
        "c8865c637e6bcd9873c1",
        "194fd15b403aa9ba0931",
        "7a74616dd5a85b7eef10",
        "9697d0c804ea30e22ac3",
        "900c0b77f5fd17da5be6",
    ),
    "wary_truce": (
        "8f98b37117ff0650bdfb",
        "a93657fa2a80bfeb782c",
    ),
    "accountability": ("6431fc7562ebcc49498b",),
    "chastened": (
        "3dbbd4b3d0eb3939d57d",
        "823de839de76b4c30236",
        "6a340dec58ae607a6944",
        "4703d30280c09103aeb9",
        "e0dd50d461481e6fe837",
        "2b8f87e6868611340e05",
    ),
    "peace_vow": ("717863a82cd40bd44b87",),
    "reluctant_mercy": ("01bfc0861d0198f9afdb",),
    "condescended": (
        "96edb60a39a7d80f3615",
        "5f1813facc6d93325ab0",
    ),
    "uneasy_truce": ("32de03a9261121e24503",),
    "shared_vision": ("f35d021b53245ec91635",),
    "intrusion": (
        "b6c2b07a36dfbf4d392e",
        "84423617ba014271f820",
    ),
    "coerced_truce": (
        "a8c0af092bdef76e1c5c",
        "98536f24c723d39a7a70",
        "84074ef52e6e46bd47c3",
    ),
    "dream_discomfort": ("ef4e02bb8ea7d5400fb6",),
    "threat_received": (
        "778534d2a0665958610f",
        "e665106a4eb0e3e4a03e",
    ),
    "callous": ("c9808763b69b42dcffb8",),
    "provoked": ("b371ed1d296c0011af1f",),
}
_REACTIONS = {
    template: reaction
    for reaction, templates in _TEMPLATES.items()
    for template in templates
}


_EFFECTS = {
    "insult": ({}, dict(like=-3, respect=-1)),
    "snub": ({}, dict(like=-2, comfort=-2)),
    "dismissive": ({}, dict(respect=-2, comfort=-1)),
    "betrayal": ({}, dict(trust=-5, like=-2)),
    "hostility": (dict(like=-2), dict(like=-4, trust=-2)),
    "suspicion": ({}, dict(trust=-2, comfort=-1)),
    "cruelty": ({}, dict(comfort=-3, like=-3)),
    "awkward_hurt": (dict(comfort=-1), dict(like=-2, comfort=-1)),
    "humor_misfire": ({}, dict(like=2, comfort=2)),
    "courtesy_misfire": ({}, dict(comfort=1)),
    "approval_misfire": ({}, dict(respect=2, like=1)),
    "advice_misfire": ({}, dict(respect=2, trust=1)),
    "disarmed": (dict(like=2, comfort=1), {}),
    "embarrassment": (dict(comfort=-1), {}),
    "praise": ({}, dict(like=2, comfort=1)),
    "fellowship": (dict(like=2, comfort=2), dict(like=2, comfort=2)),
    "support": (dict(trust=1), dict(trust=3, respect=2)),
    "approval": ({}, dict(respect=3, like=1)),
    "advice": (dict(respect=1), dict(respect=2, trust=1)),
    "scheme": (dict(trust=1), dict(respect=2)),
    "gratitude": (dict(like=1), dict(like=3, trust=2)),
    "help_received": (dict(like=2, trust=3), dict(like=1)),
    "defense": (dict(respect=1), dict(like=2, trust=2)),
    "irritation": ({}, dict(like=-1, comfort=-2)),
    "unwanted_help": (dict(comfort=-1), dict(comfort=-2)),
    "rebuffed": (dict(like=-1, comfort=-2), {}),
    "accusation": (dict(trust=-2), dict(trust=-3, respect=-1)),
    "intimidation": (dict(respect=2, comfort=-2), {}),
    "public_rebuff": (dict(like=-1, comfort=-2), dict(respect=-2)),
    "courtesy": (dict(comfort=1), dict(like=1, comfort=1)),
    "approval_given": (dict(respect=2), {}),
    "guarded_gratitude": ({}, dict(like=1, comfort=1)),
    "rescue": (dict(comfort=1), dict(like=2, trust=5)),
    "consolation": (dict(comfort=1), dict(comfort=3, trust=2)),
    "intimidating_respect": ({}, dict(respect=2, comfort=-1)),
    "confidence": (dict(trust=3), dict(like=2, trust=1)),
    "rapport": ({}, dict(like=2, trust=1)),
    "grudging_respect": ({}, dict(respect=2)),
    "welcome": (dict(trust=2, comfort=2), dict(like=2, comfort=1)),
    "confusion": ({}, dict(comfort=-1)),
    "quarrel": (dict(like=-2, trust=-2), dict(like=-3, trust=-2)),
    "menace": ({}, dict(like=-2, trust=-3, comfort=-4)),
    "public_shame": ({}, dict(like=-2, comfort=-2, trust=-2)),
    "evasion": ({}, dict(trust=-3)),
    "broken_truce": (dict(like=-5, trust=-6), dict(like=-5, trust=-6)),
    "cruel_threat": ({}, dict(like=-4, trust=-4, comfort=-3)),
    "understanding": (dict(like=1, comfort=1), dict(like=1, comfort=1)),
    "weariness": ({}, dict(like=-1, respect=-1)),
    "dark_rift": (dict(comfort=-2), dict(like=-2, comfort=-1)),
    "accord": (dict(trust=2), dict(trust=3, respect=1)),
    "restraint": ({}, dict(respect=1)),
    "wary_truce": (dict(trust=1), dict(trust=1, respect=1)),
    "accountability": (dict(comfort=1), dict(trust=3, respect=2)),
    "chastened": ({}, dict(respect=2, comfort=-2)),
    "peace_vow": (dict(trust=3), dict(trust=4, respect=2)),
    "reluctant_mercy": (dict(comfort=-1), dict(trust=1)),
    "condescended": (dict(respect=-2, comfort=-1), {}),
    "uneasy_truce": (dict(trust=-2, comfort=-1), {}),
    "shared_vision": (dict(comfort=2, trust=2), dict(comfort=2, trust=2)),
    "intrusion": ({}, dict(trust=-4, comfort=-2)),
    "coerced_truce": ({}, dict(trust=-3, comfort=-3)),
    "dream_discomfort": ({}, dict(trust=-1, comfort=-2)),
    "threat_received": (dict(comfort=-3, trust=-2), dict(respect=-1)),
    "callous": (dict(like=-2, trust=-2), {}),
    "provoked": (dict(like=-2, comfort=-2), {}),
    "interruption": ({}, dict(comfort=-2, respect=-1)),
    "medical_contempt": ({}, dict(respect=-2, trust=-1)),
    "recognition": ({}, dict(like=1, comfort=1)),
    "new_perspective": ({}, dict(respect=2, trust=1)),
    "storytelling": ({}, dict(like=2, respect=2)),
    "shared_grievance": (dict(trust=1), dict(trust=1, comfort=1)),
    "put_on_spot": ({}, dict(comfort=-2)),
    "spectral_friendship": (dict(like=2, comfort=2), {}),
    "spectral_dismissal": (dict(respect=-2), {}),
}
_LEADER_REFERENCE = re.compile(
    r"(?:[Tt]he )?(?:proud )?o_c_n(?:'s)? (?:new young )?leader\b"
    r"|[Tt]he (?:other|enemy) leader\b|[Tt]he leader of o_c_n\b"
)


def reaction_for(event):
    if event["interaction_type"] in (
        "offend",
        "praise",
        "befriend",
        "provoke",
        "appease",
        "antagonize",
    ):
        return _REACTIONS.get(delegates.template_digest(event))
    return None


def resolve_clan_event(
    game,
    owner,
    actor,
    group,
    target_group,
    events,
    adjust,
    event_factory,
    choose,
    translate,
):
    if not events:
        return

    world = game.clan
    registered = groups(world)
    clan, target = registered[group], registered[target_group]
    narrator_clan = (
        clan if group == FOUNDING_GROUP else SimpleNamespace(displayname=clan.name)
    )
    target_clan = SimpleNamespace(name=getattr(target, "displayname", target.name))
    attendance_provider = optional_callback(game, "gathering.diplomacy_delegations")
    attendance = attendance_provider() if attendance_provider is not None else None
    leader = official(owner, world, target_group, "leader")
    leader_attended = delegates.present(leader, target_group, attendance)
    new_office = (
        attendance is None
        and leader is None
        and target_group != FOUNDING_GROUP
        and not any(
            member(cat, target_group) and cat.status.is_leader
            for cat in owner.all_cats.values()
        )
    )
    eligible = []
    plans = {}
    roles = None
    if attendance is None or (
        delegates.present(actor, group, attendance) and attendance.get(target_group)
    ):
        offers = []
        for event in events:
            digest = delegates.template_digest(event)
            scene = delegates.scene_for(event, digest)
            offers.append((event, scene, _REACTIONS.get(digest)))
        required = {
            participant.role
            for _, scene, _ in offers
            if scene is not None
            for participant in scene.delegates
        }
        if required:
            roles = delegates.pools(
                owner,
                game,
                actor,
                registered,
                group,
                target_group,
                leader,
                attendance,
                required,
            )
        for event, scene, reaction in offers:
            if scene is not None:
                if not delegates.available(scene, roles):
                    continue
            elif reaction is not None and not (leader_attended or new_office):
                continue
            plans[id(event)] = scene, reaction
            eligible.append(event)
    if not eligible:
        text = adjust(
            owner,
            "m_c could not speak with the right cats from o_c_n at the Gathering.",
            main_cat=actor,
            clan=narrator_clan,
            other_clan=target_clan,
        )
        game.cur_events_list.insert(4, event_factory(text, "other_clans", [actor.ID]))
        return

    result = choose(eligible)
    scene, reaction = plans[id(result)]
    if scene is None and reaction is not None and new_office:
        with creating(owner, game, random) as lease:
            (leader,) = foreign_population(
                actor, target, "leader", 1, owner, game, random, transaction=lease
            )
            _record(
                game,
                owner,
                actor,
                leader,
                group,
                target_group,
                target,
                result,
                reaction,
                scene,
                roles,
                narrator_clan,
                target_clan,
                adjust,
                event_factory,
                translate,
            )
    else:
        _record(
            game,
            owner,
            actor,
            leader,
            group,
            target_group,
            target,
            result,
            reaction,
            scene,
            roles,
            narrator_clan,
            target_clan,
            adjust,
            event_factory,
            translate,
        )


def _record(
    game,
    owner,
    actor,
    leader,
    group,
    target_group,
    target,
    result,
    reaction,
    scene,
    roles,
    narrator_clan,
    target_clan,
    adjust,
    event_factory,
    translate,
):
    narrative = result["event_text"]
    options, participants = {}, []
    if scene is not None:
        narrative = scene.text
        options, participants = delegates.cast(scene, roles)
    elif reaction is not None:
        narrative = narrative.replace(
            "o_c_n's leader health", "o_c_n's leader's health"
        )
        narrative = narrative.replace("a storm in brewing", "a storm is brewing")
        narrative = _LEADER_REFERENCE.sub("r_c", narrative)
        narrative = narrative.replace("r_c back downs", "r_c backs down")
        options["random_cat"] = leader
        participants = [(leader, reaction)]

    changes = [
        (cat, _EFFECTS[effect]) for cat, effect in participants if effect is not None
    ]
    types = ["other_clans", "relation"] if changes else ["other_clans"]
    involved = [actor.ID, *(cat.ID for cat, _ in participants)]
    amount = result["rel_change"]
    delta = amount
    if group != FOUNDING_GROUP:
        standing = score(game.clan, group, target_group)
        delta = max(0, min(30, standing + amount)) - standing
    relation = "improved" if delta > 0 else "worsened" if delta < 0 else "neutral"
    text = adjust(
        owner,
        narrative + translate(f"hardcoded.relations_{relation}"),
        main_cat=actor,
        clan=narrator_clan,
        other_clan=target_clan,
        **options,
    )
    event = event_factory(text, types, involved)

    rollback = Graph()
    if changes:
        from scripts.events_module.consequences import change_relationship_values

        rollback.visit(actor.relationships)
        for cat, _ in changes:
            rollback.object(actor.relationships.get(cat.ID))
            rollback.visit(cat.relationships)
            rollback.object(cat.relationships.get(actor.ID))
    try:
        for cat, (actor_changes, recipient_changes) in changes:
            if actor_changes:
                change_relationship_values([cat], [actor], participants=(cat, actor), **actor_changes, log=text)
            if recipient_changes:
                change_relationship_values(
                    [actor], [cat], participants=(cat, actor), **recipient_changes, log=text
                )
        if group == FOUNDING_GROUP:
            target.relations += amount
        else:
            change(game, group, target_group, amount)
    except BaseException:
        rollback.restore()
        raise
    game.cur_events_list.insert(4, event)

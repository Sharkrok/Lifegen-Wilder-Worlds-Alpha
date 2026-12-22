from copy import deepcopy
from hashlib import sha256

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import optional_callback, rank
from . import ground_conditions
from .clinical_incidents import HEAT_ILLNESSES, heat_illness_active


REVIEWED = [
    {
        "identifier": "gen_injury_bruisessore_anymultiage1",
        "source_hash": "680c04e55b774d875094ae3a341bbe7f2e78b9a9d7a2998237b9ac5014d506fb",
        "mode": "minor_fall",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sore"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "On a walk with r_c near camp, m_c catches a paw on loose gravel and tumbles onto "
        "{PRONOUN/m_c/poss} side. r_c stays beside {PRONOUN/m_c/object} for the aching walk home.",
        "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sore"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a tumble onto loose gravel during a walk.",
                "death": "m_c died from injuries caused by a tumble onto loose gravel during a walk.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after a tumble onto loose gravel during a "
                    "walk."
                },
            }
        ],
    },
    {
        "identifier": "gen_injury_brokenbone_anymultiage1",
        "source_hash": "6a477dbf67bb84b2f583f1c1a4be357213eabcb71a5a5609fd76d73944938e3c",
        "mode": "limb_fall",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after taking a bad fall.",
                }
            ],
            "injury": [
                {"cats": ["m_c"], "injuries": ["broken bone", "dislocated joint"]}
            ],
            "tags": [],
            "relationships": [],
        },
        "text": "While walking near camp with r_c, m_c slips on loose stones and tumbles down a short slope, "
        "landing heavily on a foreleg. Keeping weight off the limb, m_c makes a slow return to camp with "
        "r_c beside {PRONOUN/m_c/object}.",
        "injury": [{"cats": ["m_c"], "injuries": ["broken bone", "dislocated joint"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a heavy landing on a foreleg after slipping down a short slope.",
                "death": "m_c died from injuries caused by a heavy landing on a foreleg after slipping down a "
                "short slope.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after a heavy landing on a foreleg after slipping "
                    "down a short slope."
                },
            }
        ],
    },
    {
        "identifier": "gen_injury_sore_anymultiage1",
        "source_hash": "38b8b1fdc9be2e05a205fe28d5c6bdc1cc953e27e82390b29d24b800073fe7fb",
        "mode": "sore_fall",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["sore"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "Walking with r_c near camp, m_c stumbles over a loose stone and lands awkwardly. r_c stays close "
        "as m_c makes a sore, careful return home.",
        "injury": [{"cats": ["m_c"], "injuries": ["sore"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a stumble over a loose stone during a walk.",
                "death": "m_c died from injuries caused by a stumble over a loose stone during a walk.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after a stumble over a loose stone during a "
                    "walk."
                },
            }
        ],
    },
    {
        "identifier": "gen_injury_tornpelt_anyskillclevermultitrait2",
        "source_hash": "d1692ad4ffa7a2be5a417c4010e147e7642bd4242b4f1ae1de3f076d88f29450",
        "mode": "dog_cover",
        "source": {
            "history": [],
            "injury": [
                {"cats": ["m_c"], "injuries": ["torn pelt", "scrapes", "small cut"]}
            ],
            "tags": [],
            "relationships": [],
        },
        "text": "A dog approaches m_c and r_c near camp. The two duck into thorny scrub and wait for it to pass. "
        "m_c catches {PRONOUN/m_c/poss} pelt on the thorns, and r_c stays nearby for the return to camp.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["torn pelt", "scrapes", "small cut"]}
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by scratches from thorny cover while waiting for a dog to pass.",
                "death": "m_c died from injuries caused by scratches from thorny cover while waiting for a "
                "dog to pass.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after scratches from thorny cover while waiting "
                    "for a dog to pass."
                },
            }
        ],
    },
    {
        "identifier": "gen_injury_tornpelt_anyskillclevermultitrait1",
        "source_hash": "f3e5eb38e86271d6939d7542fc66181f3db8844cf3a919520a2a21465d94af40",
        "mode": "fox_cover",
        "source": {
            "history": [],
            "injury": [
                {"cats": ["m_c"], "injuries": ["torn pelt", "scrapes", "small cut"]}
            ],
            "tags": [],
            "relationships": [],
        },
        "text": "A fox approaches m_c and r_c near camp. The two duck into thorny scrub and wait for it to pass. "
        "m_c catches {PRONOUN/m_c/poss} pelt on the thorns, and r_c stays nearby for the return to camp.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["torn pelt", "scrapes", "small cut"]}
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by scratches from thorny cover while waiting for a fox to pass.",
                "death": "m_c died from injuries caused by scratches from thorny cover while waiting for a "
                "fox to pass.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after scratches from thorny cover while waiting "
                    "for a fox to pass."
                },
            }
        ],
    },
    {
        "identifier": "dst_injury_crackedpadsapp1",
        "source_hash": "40096ee879e49c59e5057c27d0f13f4a21d8d628037de2e30295a343147c62c0",
        "mode": "tracking",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["cracked pads"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "After a long stretch of tracking prey with r_c, m_c notices that {PRONOUN/m_c/poss} pads are "
        "cracked and sore. r_c brings the lesson to a halt and takes {PRONOUN/m_c/object} back to camp to "
        "rest.",
        "injury": [{"cats": ["m_c"], "injuries": ["cracked pads"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by cracked pads after tracking prey with a mentor.",
                "death": "m_c died from injuries caused by cracked pads after tracking prey with a mentor.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after cracked pads after tracking prey with a "
                    "mentor."
                },
            }
        ],
    },
    {
        "identifier": "dst_injury_sprain_anymultiage6",
        "source_hash": "6e2e4e057b5ce296d99be9155ea48211fc1bdca3610883e34bd809b3f4040768",
        "mode": "mud_desert",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "Rain has left slick mud across camp. m_c slips while crossing between the dens and sprains a paw.",
        "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
        "history": [],
        "relationships": [],
        "exposure": "mud",
        "camp": True,
        "source_season": ["leaf-bare"],
    },
    {
        "identifier": "gen_injury_sprain_anymultiage6",
        "source_hash": "6e2e4e057b5ce296d99be9155ea48211fc1bdca3610883e34bd809b3f4040768",
        "mode": "mud_camp",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "Rain has left slick mud across camp. m_c slips while crossing between the dens and sprains a paw.",
        "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
        "history": [],
        "relationships": [],
        "exposure": "mud",
        "camp": True,
        "source_season": ["newleaf", "leaf-fall"],
    },
    {
        "identifier": "pln_injury_sprain_anyany1",
        "source_hash": "6e2e4e057b5ce296d99be9155ea48211fc1bdca3610883e34bd809b3f4040768",
        "mode": "mud_plains",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "Rain has left slick mud across camp. m_c slips while crossing between the dens and sprains a paw.",
        "injury": [{"cats": ["m_c"], "injuries": ["sprain"]}],
        "history": [],
        "relationships": [],
        "exposure": "mud",
        "camp": True,
        "source_season": ["any"],
    },
    {
        "identifier": "mtn_injury_brokenbone_multiany1",
        "source_hash": "69815f49d3e4eb41647d177976eb7b616328a45fdd1bb030452b694d82fc8e18",
        "mode": "snow_ledge",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred when {PRONOUN/m_c/subject} fell through a snowdrift and "
                    "down the mountain.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after falling down the "
                    "mountain.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "With r_c beside {PRONOUN/m_c/object}, m_c crosses a snow-covered path near camp. A drift hides "
        "the edge of a short rocky drop. m_c breaks through the crust and lands heavily on a foreleg. r_c "
        "stays with {PRONOUN/m_c/object} for the careful trip home.",
        "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred after falling from a snow-covered ledge.",
                "death": "m_c died from a broken bone sustained in a fall from a snow-covered ledge.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after an injured paw or limb."
                },
            }
        ],
        "exposure": "snow",
        "camp": False,
        "source_season": ["leaf-fall", "leaf-bare"],
    },
    {
        "identifier": "multi_injury_leafbarebrokenbone1",
        "source_hash": "24a6dddebf812fe7dc3f3c570fd84cbdd1fb978431796bd9f080351b95bea1ee",
        "mode": "frozen_path",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred after slipping on ice.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after slipping on ice.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "m_c and r_c pick their way across a frozen path near camp. A paw slips on a glazed patch, and m_c "
        "lands heavily, breaking a bone. r_c helps {PRONOUN/m_c/object} make a slow return home.",
        "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred after slipping on ice.",
                "death": "m_c died from {PRONOUN/m_c/poss} wounds after slipping on ice.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after an injured paw or limb."
                },
            }
        ],
        "exposure": "ice",
        "camp": False,
        "source_season": ["leaf-bare"],
    },
    {
        "identifier": "bch_injury_crackedpads_anyapprentice1",
        "source_hash": "e187ebdf77603a5d0db7229bb09f966d0713660c40110084832325414abb0b4a",
        "mode": "salt_pads",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["cracked pads"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "After a long walk along the gritty shoreline with r_c, m_c's pads are cracked and sore. Saltwater "
        "stings them as the two turn back toward camp, and r_c stays nearby for the return.",
        "injury": [{"cats": ["m_c"], "injuries": ["cracked pads"]}],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after an injured paw or limb."
                },
            }
        ],
        "exposure": "saltwater",
        "camp": False,
    },
    {
        "identifier": "bch_injury_crackedpads_any1",
        "source_hash": "32dd547d9fa6268f3ac0c1e2c396d8d40e932a9bb38c8fdda3ee2d8032771ca2",
        "mode": "shore_cut",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["cracked pads"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "Walking beside r_c along the shoreline, m_c catches a paw on a sharp stone. The cut stings, and "
        "r_c stays close for the trip back to camp.",
        "injury": [{"cats": ["m_c"], "injuries": ["small cut"]}],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after an injured paw or limb."
                },
            }
        ],
        "exposure": "shore",
        "camp": False,
    },
    {
        "identifier": "wtlnd_injury_sore_anymultiage1",
        "source_hash": "543f2d49b269d3389e3f9a668ca36d52dc9d533d06b9f1cbe19134be72c5d8a9",
        "mode": "wetlands_walk",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["sore"]}],
            "tags": [],
            "relationships": [],
        },
        "text": "After picking a route through thick mud and tangled vegetation with r_c, m_c returns to camp "
        "stiff and aching. r_c stays nearby as {PRONOUN/m_c/subject} {VERB/m_c/settle/settles} down to "
        "rest.",
        "injury": [{"cats": ["m_c"], "injuries": ["sore"]}],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed with cat_from and helped {PRONOUN/cat_from/object} "
                    "return to camp after an injured paw or limb."
                },
            }
        ],
        "exposure": "wetlands",
        "camp": False,
    },
]

REVIEWED += [
    {
        "identifier": "dst_injury_bruisessore_anymultiage1",
        "source_hash": "81d99d83c08486af3e6a9ce5414ebaff9d86bbeb3bd5ec9a3b093ab50f800e6f",
        "mode": "rain_slip",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sore"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "On a walk near camp with r_c, m_c slips on ground made slick by the rain and lands on "
        "{PRONOUN/m_c/poss} side. r_c stays beside {PRONOUN/m_c/object} for the aching walk back to the "
        "dens.",
        "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sore"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from complications of injuries sustained in a fall on rain-soaked "
                "ground.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed beside cat_from and helped "
                    "{PRONOUN/cat_from/object} return to camp after slipping on "
                    "rain-soaked ground."
                },
            }
        ],
        "camp": False,
        "source_season": ["leaf-bare"],
        "exposure": "mud",
    },
    {
        "identifier": "dst_injury_anyrainyfall",
        "source_hash": "101b19ca6e14607bcc35177a98c845a72186a1dc8f93e8faacd63f487a00aaa8",
        "mode": "rain_tumble",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sprain", "sore"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Rain has left slippery mud along the path near camp. Walking beside r_c, m_c loses "
        "{PRONOUN/m_c/poss} footing and tumbles awkwardly. r_c helps {PRONOUN/m_c/object} make a slow "
        "return to the dens.",
        "injury": [{"cats": ["m_c"], "injuries": ["bruises", "sprain", "sore"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from complications of injuries sustained in a fall on rain-soaked "
                "ground.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_to stayed beside cat_from and helped "
                    "{PRONOUN/cat_from/object} return to camp after slipping on "
                    "rain-soaked ground."
                },
            }
        ],
        "camp": False,
        "source_season": ["leaf-bare"],
        "exposure": "mud",
    },
    {
        "identifier": "dst_injury_jointpain_anysenioradultsenior1",
        "source_hash": "8dc99b0ba973d5919e6cf76ffd235433640465ddc10b44a5096335f5df6c84ac",
        "mode": "joint_rain_guess",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["joint pain"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "m_c wakes with aching joints and wonders whether rain is on the way. For now, "
        "{PRONOUN/m_c/subject} {VERB/m_c/find/finds} a comfortable nest and rests.",
        "injury": [{"cats": ["m_c"], "injuries": ["joint pain"]}],
        "history": [],
        "relationships": [],
        "camp": True,
        "source_season": ["leaf-fall"],
        "actor_ages": ["senior adult", "senior"],
        "resting": True,
        "onset": True,
    },
    {
        "identifier": "dst_injury_jointpain_anysenioradultsenior_leafbare",
        "source_hash": "73c14a998b137c2a8d142a0c89f7549b5ed360f3c35d147fe02a2ac57b152524",
        "mode": "joint_rain",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["joint pain"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Rain keeps m_c close to the dens today. {PRONOUN/m_c/subject/CAP} {VERB/m_c/pause/pauses} to "
        "stretch aching joints before settling in a sheltered nest.",
        "injury": [{"cats": ["m_c"], "injuries": ["joint pain"]}],
        "history": [],
        "relationships": [],
        "camp": True,
        "source_season": ["leaf-bare"],
        "actor_ages": ["senior adult", "senior"],
        "resting": True,
        "onset": True,
        "exposure": "rain",
    },
    {
        "identifier": "dst_injury_agesunburn_anysenioradultsenior1",
        "source_hash": "861f40b8540c49e88e87591c93aeb1a158e5452ca3fed8d98310ed53f68265f7",
        "mode": "elder_heat",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "The heatwave leaves m_c suffering from heat exhaustion. {PRONOUN/m_c/subject/CAP} "
        "{VERB/m_c/retreat/retreats} to a cool place in camp for water and rest.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [],
        "camp": True,
        "source_season": ["newleaf", "greenleaf", "leaf-fall"],
        "actor_ages": ["senior adult", "senior"],
        "resting": True,
        "onset": True,
        "exposure": "heatwave",
    },
    {
        "identifier": "fst_injury_shivering_multiapprentice1",
        "source_hash": "ac64422fd3f5f80fc7447b80ac6eaa040a44c25fca2238ae0c43485f81e7f2ef",
        "mode": "pond_bank",
        "source": {
            "history": [
                {
                    "cats": ["m_c", "r_c"],
                    "scar": "m_c got frostbitten after falling into a frozen pond.",
                    "death": "m_c died from the cold after falling into a frozen pond.",
                }
            ],
            "injury": [{"cats": ["m_c", "r_c"], "injuries": ["cold_injury"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["trust", "respect"],
                    "amount": 30,
                    "mutual": False,
                    "log": {
                        "cats_from": "cat_to saved cat_from from drowning in a frozen "
                        "pond."
                    },
                }
            ],
        },
        "source_m_c": {
            "age": ["any"],
            "status": ["apprentice", "medicine cat apprentice", "mediator apprentice"],
            "relationship_status": ["likes"],
            "skill": [],
            "not_skill": [],
            "trait": [
                "daring",
                "adventurous",
                "oblivious",
                "bold",
                "competitive",
                "arrogant",
                "confident",
                "ambitious",
                "playful",
            ],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "During an outing with {PRONOUN/m_c/poss} mentor r_c, m_c steps onto thin ice at the edge of the "
        "pond and breaks through into shallow water. r_c helps {PRONOUN/m_c/object} scramble back onto the "
        "bank and returns with the shivering apprentice to camp for warmth.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from complications of cold exposure after breaking through thin ice at a "
                "pond edge.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "respect"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_to helped cat_from out of shallow freezing water and brought "
                    "{PRONOUN/cat_from/object} back to camp for warmth."
                },
            }
        ],
        "camp": False,
        "source_season": ["leaf-bare"],
        "mentor_rescue": True,
        "source_r_c": {
            "age": ["any"],
            "status": ["apprentice", "medicine cat apprentice", "mediator apprentice"],
            "relationship_status": [],
            "skill": ["-SWIMMER,1"],
            "not_skill": [],
            "trait": [
                "daring",
                "adventurous",
                "oblivious",
                "bold",
                "playful",
                "childish",
                "ambitious",
                "confident",
                "arrogant",
                "competitive",
            ],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "exposure": "iced_pond",
    },
]

REVIEWED += [
    {
        "identifier": "bch_death_heat_multiapp3",
        "source_hash": "b0607615cc7ff042b4955f28b569027995ff9ae3eca873ac4b43620c2ca875d6",
        "mode": "heat_mentor_shade",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died due to dehydration and heat exhaustion.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent"],
            "status": ["apprentice"],
            "relationship_status": [],
            "dies": True,
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "During the heatwave, r_c finds m_c panting in the shade beside the apprentices' den. "
        "Recognizing signs of heat exhaustion, r_c brings water and stays nearby while m_c "
        "rests.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to brought cat_from water and stayed nearby while "
                    "{PRONOUN/cat_from/subject} {VERB/cat_from/were/was} "
                    "unwell."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["adolescent"],
        "actor_roles": ["apprentice"],
        "onset": True,
        "exposure": "heatwave",
        "camp_helper": "mentor",
        "source_r_c": {
            "age": ["young adult", "adult", "senior adult"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "bch_death_heat_multiapp4",
        "source_hash": "a13023facd59e0f3d0972781179eb4802834b22c44b55924ec9e573a6f104ed3",
        "mode": "heat_apprentice_camp",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was claimed by dehydration and heat exhaustion.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent"],
            "status": ["apprentice"],
            "dies": True,
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "The heatwave leaves m_c weak and dizzy even in camp. {PRONOUN/m_c/subject/CAP} "
        "{VERB/m_c/settle/settles} in a cool, sheltered spot with water, exhausted by the heat.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["adolescent"],
        "actor_roles": ["apprentice"],
        "onset": True,
        "exposure": "heatwave",
    },
    {
        "identifier": "bch_death_heat_multiapp6",
        "source_hash": "4e3a122c4fbbe7e82434632e1339e187ea75824ddad754bacd9e6384e8c1777a",
        "mode": "heat_mentor_nest",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was claimed by dehydration and heat exhaustion.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent"],
            "status": ["apprentice"],
            "relationship_status": [],
            "dies": True,
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "r_c notices m_c struggling in the heatwave and helps {PRONOUN/m_c/object} move to a "
        "cooler nest. m_c has heat exhaustion and needs water and rest; r_c stays to make sure "
        "{PRONOUN/m_c/subject} {VERB/m_c/have/has} both.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to brought cat_from water and stayed nearby while "
                    "{PRONOUN/cat_from/subject} {VERB/cat_from/were/was} "
                    "unwell."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["adolescent"],
        "actor_roles": ["apprentice"],
        "onset": True,
        "exposure": "heatwave",
        "camp_helper": "mentor",
        "source_r_c": {
            "age": ["young adult", "adult", "senior adult"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "dst_injury_bruises_kitten3",
        "source_hash": "c2cf6ad27bcd7255a17eb9077b6bad7f046ab33110c0bd471dadb4a598c0e373",
        "mode": "kit_play_bruises",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["bruises", "dehydrated"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["kitten"],
            "trait": ["unruly", "bullying", "impulsive", "noisy", "attention-seeker"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "An energetic play fight in camp leaves m_c with a few bruises. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/take/takes} a break beside the nursery before "
        "playing again.",
        "injury": [{"cats": ["m_c"], "injuries": ["bruises"]}],
        "history": [],
        "relationships": [],
        "camp": True,
        "source_season": ["any"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "resting": False,
        "actor_roles": ["kitten"],
        "maximum_moons": 5,
    },
    {
        "identifier": "dst_injury_dehydrated_greenleaf_anymultiage1",
        "source_hash": "0f70336bbc301600cf47c671ea44071e2c23a7d486c5e4cb7cfdb25902ed9ee7",
        "mode": "heat_camp",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "During the heatwave, m_c becomes dizzy and unusually tired in the camp clearing. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/retreat/retreats} to the shade for water and rest "
        "as heat exhaustion takes its toll.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["adolescent", "young adult", "adult", "senior adult", "senior"],
        "onset": True,
        "exposure": "heatwave",
    },
    {
        "identifier": "dst_injury_headache_anymultiage2",
        "source_hash": "0d2279b1bfb8b97afad3d7a4db99375a18809d3fb3c058324626614be82b95b6",
        "mode": "heat_headache",
        "source": {
            "history": [],
            "injury": [
                {"cats": ["m_c"], "injuries": ["severe headache"]},
                {"cats": ["m_c"], "injuries": ["dehydrated"]},
            ],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["warrior", "apprentice"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "The heatwave leaves m_c with a pounding headache and heavy, tired limbs. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/stop/stops} what {PRONOUN/m_c/subject} "
        "{VERB/m_c/are/is} doing and settles in a cool, sheltered nest to recover from heat "
        "exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["adolescent", "young adult", "adult", "senior adult", "senior"],
        "actor_roles": ["warrior", "apprentice"],
        "onset": True,
        "exposure": "heatwave",
    },
    {
        "identifier": "dst_injury_agesunburn_anysenioradultsenior2",
        "source_hash": "8864efc6234bfe088ace036bf2b3c8a213aab79d4192a59990c84dc9dfc45047",
        "mode": "heat_elder",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "trait": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Despite keeping water close at hand, m_c develops heat exhaustion during the heatwave. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/rest/rests} in the coolest shelter available, "
        "taking small drinks of water.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["senior adult", "senior"],
        "onset": True,
        "exposure": "heatwave",
    },
    {
        "identifier": "dst_injury_agesunburn_anysenioradultsenior3",
        "source_hash": "8fc7ce9fba56d83b8d855f6d46b7868e1c0a58449ba1f990d96dca12ae0d7215",
        "mode": "water_apprentice",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": ["clan:apprentice"],
            "relationships": [
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["trust", "like"],
                    "amount": 10,
                    "log": {
                        "cats_from": "cat_from appreciated cat_to bringing "
                        "{PRONOUN/cat_from/object} water-soaked moss "
                        "when {PRONOUN/cat_from/subject} "
                        "{VERB/cat_from/were/was} dehydrated."
                    },
                },
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["respect", "comfort"],
                    "amount": 10,
                    "log": {
                        "cats_from": "cat_from wanted to make sure cat_to was okay "
                        "when {PRONOUN/cat_to/subject} "
                        "{VERB/cat_to/were/was} dehydrated."
                    },
                },
            ],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "trait": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "r_c brings water-soaked moss to m_c's nest. Already recovering from dehydration, m_c "
        "gratefully takes a drink while the apprentice waits nearby.",
        "injury": [],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to brought cat_from water and stayed nearby while "
                    "{PRONOUN/cat_from/subject} {VERB/cat_from/were/was} "
                    "unwell."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf", "leaf-fall", "newleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["senior adult", "senior"],
        "requires_condition": "dehydrated",
        "episode_family": "dehydration care",
        "camp_helper": "apprentice",
        "source_r_c": {
            "status": ["apprentice"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "helper_roles": ["apprentice"],
        "helper_minimum_moons": 6,
    },
    {
        "identifier": "dst_injury_agesunburn_anysenioradultsenior4",
        "source_hash": "7f08a5b6274da43f08bf7728ba4bb154929ea5c3ec47b0bd28538854653a8773",
        "mode": "water_healer",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["clan"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["trust", "respect"],
                    "amount": 10,
                    "log": {
                        "cats_from": "cat_from noticed cat_to's commitment to "
                        "caring for the older cats in the Clan during "
                        "a heatwave."
                    },
                },
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["comfort"],
                    "amount": 10,
                    "log": {
                        "cats_from": "When cat_from became dehydrated, cat_to "
                        "cared for {PRONOUN/cat_from/object}."
                    },
                },
            ],
        },
        "source_m_c": {
            "age": ["senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "During the heatwave, r_c checks on m_c, who is recovering from dehydration. r_c brings "
        "water and helps make the nest more sheltered, staying until m_c is settled.",
        "injury": [],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to brought cat_from water and stayed nearby while "
                    "{PRONOUN/cat_from/subject} {VERB/cat_from/were/was} "
                    "unwell."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "resting": True,
        "actor_ages": ["senior adult", "senior"],
        "requires_condition": "dehydrated",
        "episode_family": "dehydration care",
        "exposure": "heatwave",
        "camp_helper": "healer",
        "source_r_c": {
            "skill": ["HEALER,2"],
            "age": ["any"],
            "status": ["any"],
            "relationship_status": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
            "medicine cat apprentice",
        ],
        "helper_minimum_moons": 6,
    },
]

REVIEWED += [
    {
        "identifier": "dst_injury_flame_anymultiage1",
        "source_hash": "7a201ca23a7c21fad1ca7a5dc688400189138b3e94dfe31bf10d9932f8d25353",
        "mode": "nursery_embers_desert",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died from wounds taken while defending the nursery from "
                    "fire.",
                }
            ],
            "injury": [
                {"cats": ["m_c"], "injuries": ["burn"]},
                {"cats": ["m_c"], "injuries": ["scrapes"]},
                {"cats": ["m_c"], "injuries": ["dehydrated"]},
                {"cats": ["m_c"], "injuries": ["sore"]},
            ],
            "tags": ["clan:kitten"],
            "relationships": [
                {
                    "cats_from": ["clan"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["respect"],
                    "amount": 15,
                    "log": {
                        "cats_from": "cat_to impressed cat_from when "
                        "{PRONOUN/cat_to/subject} rescued the kits "
                        "from the burning nursery."
                    },
                }
            ],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "skill": ["any"],
            "relationship_status": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_r_c": {},
        "text": "Embers from the wildfire blow into the nursery bedding. m_c carries r_c to the open "
        "clearing, scorching {PRONOUN/m_c/poss} own pelt while escaping the flames.",
        "injury": [{"cats": ["m_c"], "injuries": ["burn", "severe burn"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c's pelt was burned while escaping the wildfire.",
                "death": "m_c died from burns sustained while escaping the wildfire.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["trust", "comfort"],
                "amount": 10,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to carried cat_from away from the nursery fire."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["leaf-fall", "newleaf", "greenleaf"],
        "minimum_moons": 12,
        "actor_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "exposure": "wildfire",
        "suppress_additional": True,
        "camp_helper": "ward",
        "ward": True,
        "helper_roles": ["kitten", "newborn"],
        "helper_minimum_moons": 0,
        "helper_maximum_moons": 5,
    },
    {
        "identifier": "dst_injury_spikyspinifex2",
        "source_hash": "71fd9650a7b41d78750a650650c077518a2e555439e4cf7afca3754023685156",
        "mode": "spinifex_escape",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "Spiky spinifex started a fire that burned m_c.",
                    "death": "m_c died to an infected cut.",
                },
                {
                    "cats": ["r_c"],
                    "scar": "Spiky spinifex started a fire that burned m_c.",
                    "death": "m_c died to an infected cut.",
                },
            ],
            "injury": [
                {"cats": ["m_c"], "injuries": ["burn", "severe burn"]},
                {"cats": ["r_c"], "injuries": ["burn", "severe burn"]},
            ],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["clan"],
                    "cats_to": ["m_c", "r_c"],
                    "mutual": False,
                    "values": ["respect"],
                    "amount": 10,
                    "log": {
                        "cats_from": "cat_from heard about how cat_to was burned "
                        "trying to clear dangerous flaming bushes out "
                        "of the Clan's way."
                    },
                }
            ],
        },
        "source_m_c": {
            "age": ["senior", "adolescent", "young adult", "adult", "senior adult"],
            "status": ["any"],
            "trait": [
                "bold",
                "careful",
                "confident",
                "daring",
                "fierce",
                "loving",
                "loyal",
                "nervous",
                "responsible",
                "righteous",
                "sincere",
                "thoughtful",
                "wise",
            ],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_r_c": {
            "age": ["senior", "adolescent", "young adult", "adult", "senior adult"],
            "status": ["any"],
            "trait": [
                "bold",
                "careful",
                "confident",
                "daring",
                "fierce",
                "loving",
                "loyal",
                "nervous",
                "responsible",
                "righteous",
                "sincere",
                "thoughtful",
                "wise",
            ],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "As the wildfire reaches the spinifex near camp, m_c and r_c help each other through a "
        "gap in the burning grass. Both make it to open ground, but the flames leave them with "
        "burns.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["burn", "severe burn"]},
            {"cats": ["r_c"], "injuries": ["burn", "severe burn"]},
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c's pelt was burned while escaping the wildfire.",
                "death": "m_c died from burns sustained while escaping the wildfire.",
            },
            {
                "cats": ["r_c"],
                "scar": "m_c's pelt was burned while escaping the wildfire.",
                "death": "m_c died from burns sustained while escaping the wildfire.",
            },
        ],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": True,
                "log": {
                    "cats_from": "cat_from and cat_to helped each other escape the "
                    "wildfire."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 12,
        "actor_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "exposure": "wildfire",
        "suppress_additional": True,
        "camp_helper": "companion",
        "ward": False,
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "fst_injury_burn_greenleafany1",
        "source_hash": "ec43d6e45864b12b8865304f845cb81e7cbec4caf77885a04d89aceb95bc5b19",
        "mode": "camp_fire_escape",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c's pelt was burned by a forest fire.",
                    "death": "m_c died from {PRONOUN/m_c/poss} burns after a forest fire.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["burn", "severe burn"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_r_c": {},
        "text": "Flames catch m_c's fur as the wildfire reaches the camp entrance. r_c helps "
        "{PRONOUN/m_c/object} pull free and smother the burning fur. The two reach open ground, "
        "where they can check m_c's burns.",
        "injury": [{"cats": ["m_c"], "injuries": ["burn", "severe burn"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c's pelt was burned while escaping the wildfire.",
                "death": "m_c died from burns sustained while escaping the wildfire.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": True,
                "log": {
                    "cats_from": "cat_from and cat_to helped each other escape the "
                    "wildfire."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 12,
        "actor_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "exposure": "wildfire",
        "suppress_additional": True,
        "camp_helper": "companion",
        "ward": False,
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "fst_injury_burn_greenleafmultiage1",
        "source_hash": "71083e038149304872618f41a6e43d4b0b9456181f233fb0a61a583e8ea7a54e",
        "mode": "nursery_embers_forest",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c's pelt was burned by a forest fire.",
                    "death": "m_c died from {PRONOUN/m_c/poss} burns after a forest fire.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["severe burn"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["trust", "respect"],
                    "amount": 30,
                    "mutual": False,
                    "log": {
                        "cats_from": "cat_from was rescued from a burning nursery "
                        "by cat_to, even at the expense of cat_to's "
                        "pelt."
                    },
                }
            ],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "trait": [
                "ambitious",
                "bold",
                "daring",
                "fierce",
                "righteous",
                "strict",
                "compassionate",
                "confident",
                "calm",
                "loyal",
                "loving",
                "responsible",
                "arrogant",
                "competitive",
            ],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_r_c": {
            "age": ["kitten", "newborn"],
            "status": ["kitten", "newborn"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "An ember from the wildfire catches in the nursery bedding. m_c pulls r_c out through "
        "the smoke and carries {PRONOUN/r_c/object} to safety, burning {PRONOUN/m_c/poss} pelt "
        "during the escape.",
        "injury": [{"cats": ["m_c"], "injuries": ["severe burn"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c's pelt was burned while escaping the wildfire.",
                "death": "m_c died from burns sustained while escaping the wildfire.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["trust", "comfort"],
                "amount": 10,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to carried cat_from away from the nursery fire."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 12,
        "actor_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "exposure": "wildfire",
        "suppress_additional": True,
        "camp_helper": "ward",
        "ward": True,
        "helper_roles": ["kitten", "newborn"],
        "helper_minimum_moons": 0,
        "helper_maximum_moons": 5,
    },
]

REVIEWED += [
    {
        "identifier": "gen_death_heat_greenleaf1",
        "source_hash": "6832bca25a9113db2c08f2a57f777ad54d68dff0c480c194e2f0b76554f6fa98",
        "mode": "heat_classic_camp",
        "source": {
            "history": [
                {"cats": ["m_c"], "death": "m_c died of dehydration and heat stroke."}
            ],
            "injury": [],
            "tags": ["classic"],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["any"],
            "status": ["any"],
            "dies": True,
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "During the heatwave, m_c becomes confused and unsteady in camp. r_c helps "
        "{PRONOUN/m_c/object} into shelter and stays nearby as {PRONOUN/m_c/subject} "
        "{VERB/m_c/receive/receives} water and care for heat stroke.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat stroke"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat stroke that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "classic_only": True,
        "resting": True,
        "camp_helper": "companion",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "bch_death_heat_multiapp1",
        "source_hash": "964e0ae7da35605a048506c88a707631e149703531073c7d4695945e0054d473",
        "mode": "heat_classic_mentor",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c succumbed to dehydration and overheating.",
                }
            ],
            "injury": [],
            "tags": ["classic"],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent"],
            "status": ["apprentice"],
            "dies": True,
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "r_c finds m_c panting heavily and stumbling beside the apprentices' den during the "
        "heatwave. The mentor helps {PRONOUN/m_c/object} into the coolest shelter available, "
        "where m_c can be cared for after developing heat stroke.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat stroke"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat stroke that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": True,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "actor_roles": ["apprentice"],
        "classic_only": True,
        "resting": True,
        "camp_helper": "mentor",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "dst_death_any_mirage1",
        "source_hash": "00521ab9ebf4deff2e2b68bf562be3d7a5469bdf7b9345e1b6afa9d1657dc9c5",
        "mode": "heat_mirage_return",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was misled by a mirage and died of dehydration.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["apprentice", "warrior", "deputy", "leader"],
            "dies": True,
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "Crossing the hot sand with r_c, m_c becomes dizzy and mistakes a shimmer on the horizon "
        "for water. r_c steers {PRONOUN/m_c/object} back toward camp. The outing ends with m_c "
        "resting in shelter with heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": False,
        "source_season": ["greenleaf", "newleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "actor_roles": ["apprentice", "warrior", "deputy", "leader"],
        "biome": "desert",
        "activity_kinds": ["hunting", "border"],
    },
    {
        "identifier": "dst_injury_dehydrated_nonleafbare_anymultiage1",
        "source_hash": "1cf47cc6c2666f148db4b9b22b8d00495e2e99989d6a50164fd2fce955d021cd",
        "mode": "heat_exertion_return",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "An outing with r_c during the heatwave leaves m_c dizzy and unusually tired. The two "
        "cut their work short and return to camp, where m_c rests in the shade with water while "
        "recovering from heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": False,
        "source_season": ["leaf-fall", "newleaf"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "biome": "desert",
        "activity_kinds": ["training", "hunting", "border"],
    },
    {
        "identifier": "dst_injury_dehydrated_anymultiagestatustrait1",
        "source_hash": "65d6300bf2c32f45c6ba8587dc9504bba2b7f9462263f983412a803cb15ebc8f",
        "mode": "heat_training_return",
        "source": {
            "history": [],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["apprentice", "warrior", "deputy", "leader"],
            "trait": [
                "adventurous",
                "ambitious",
                "bold",
                "daring",
                "fierce",
                "troublesome",
            ],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "During a training session with r_c in the heatwave, m_c becomes dizzy and unsteady. The "
        "pair stops practising and returns to the dens, where m_c rests with water and shelter "
        "while recovering from heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": False,
        "source_season": ["any"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "actor_roles": ["apprentice", "warrior", "deputy", "leader"],
        "biome": "desert",
        "activity_kinds": ["training"],
    },
    {
        "identifier": "dst_injury_showoffapp1",
        "source_hash": "ac878c3c9f6476e01152b81054dae1182e1ca7d58808d9453622d51713b47afe",
        "mode": "heat_apprentice_return",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died after pushing {PRONOUN/m_c/poss} limits too far in "
                    "the hot sun.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["apprentice"],
            "trait": [
                "ambitious",
                "arrogant",
                "childish",
                "competitive",
                "confident",
                "fierce",
                "flamboyant",
                "loyal",
                "oblivious",
                "righteous",
                "sincere",
            ],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Trying to keep up with r_c during the heatwave, m_c becomes dizzy and starts to "
        "stumble. The mentor ends the outing and brings the apprentice back to camp for water, "
        "shelter and rest after developing heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from return to shelter after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": False,
        "source_season": ["any"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "actor_roles": ["apprentice"],
        "biome": "desert",
        "activity_kinds": ["training", "hunting", "border"],
    },
]

REVIEWED += [
    {
        "identifier": "bch_injury_dehydrated_anyapprentice1",
        "source_hash": "376e74e3d17b034be1367a96bce465ef8c905e39ccbe92fe0d321eb885ec1868",
        "mode": "shore_safety",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died of dehydration after drinking salt water.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["respect"],
                    "amount": -10,
                    "log": {
                        "cats_from": "cat_to ignored cat_from's warnings about "
                        "salt water and became dehydrated."
                    },
                }
            ],
        },
        "source_m_c": {
            "status": ["apprentice"],
            "relationship_status": ["app/mentor"],
            "trait": ["troublesome", "strange"],
            "age": ["any"],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_r_c": {
            "age": ["any"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Walking along the shore with r_c, m_c lowers {PRONOUN/m_c/poss} head toward the "
        "seawater for a drink. r_c stops {PRONOUN/m_c/object} and explains why salt water cannot "
        "quench a cat's thirst. m_c leaves the seawater alone and follows the mentor back toward "
        "camp.",
        "injury": [],
        "history": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "respect"],
                "amount": 3,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to showed cat_from how to avoid drinking seawater "
                    "during their outing."
                },
            }
        ],
        "camp": False,
        "source_season": ["any"],
        "actor_roles": ["apprentice"],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "exposure": "saltwater",
        "activity_kinds": ["hunting", "border"],
        "category": "misc",
        "lesson": "seawater_is_not_drinking_water",
        "episode_family": "shore safety",
    }
]

REVIEWED += [
    {
        "identifier": "dst_injury_dehyrated_war_anyapprentice2",
        "source_hash": "14fbf99120b6194e658ce24b6e5bd1c742648cbd8dbc69bc3b70978b81d866ee",
        "mode": "mission_war_border",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c became dehydrated during greenleaf patrols and died.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["dehydrated"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["apprentice"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_optional": {"sub_type": ["war"], "other_clan": {}},
        "text": "Returning from a wartime patrol along the o_c_n border with r_c, m_c becomes dizzy and "
        "unusually weak. The mentor helps the apprentice back to shelter in camp, where m_c can "
        "rest with water while recovering from heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion after a wartime border patrol.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter after "
                    "{PRONOUN/cat_from/subject} became unwell during the "
                    "mission."
                },
            }
        ],
        "camp": False,
        "source_season": ["greenleaf"],
        "minimum_moons": 6,
        "actor_roles": ["apprentice"],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "exposure": "heatwave",
        "mission_kind": "war_border",
        "reciprocal_onset": False,
        "suppress_additional": True,
    },
    {
        "identifier": "dst_injury_war_clawwound_anymultitraitmultistatus1",
        "source_hash": "651a5154a69c8282090f5364b78d5e152cba26914ff35c30b49273df64d5fe04",
        "mode": "mission_raid",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died from sunstroke after raiding in unfamiliar ground.",
                }
            ],
            "injury": [{"cats": ["m_c", "r_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": True,
                    "values": ["trust"],
                    "amount": 15,
                    "log": {
                        "cats_from": "cat_from and cat_to raided an enemy Clan's "
                        "territory together."
                    },
                }
            ],
        },
        "source_m_c": {
            "status": ["apprentice", "warrior", "leader", "deputy"],
            "trait": [
                "fierce",
                "bloodthirsty",
                "charismatic",
                "bold",
                "daring",
                "ambitious",
                "confident",
                "adventurous",
                "vengeful",
                "competitive",
                "rebellious",
                "flamboyant",
            ],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "source_optional": {
            "sub_type": ["war"],
            "other_clan": {"current_rep": ["hostile"], "changed": -2},
        },
        "text": "The raid on o_c_n leaves m_c and r_c dizzy and unsteady in the heat. The two help each "
        "other back to camp and settle in shelter with water while recovering from heat "
        "exhaustion.",
        "injury": [{"cats": ["m_c", "r_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion after the raid on o_c_n.",
            },
            {
                "cats": ["r_c"],
                "death": "m_c died from heat exhaustion after the raid on o_c_n.",
            },
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": True,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter after "
                    "{PRONOUN/cat_from/subject} became unwell during the "
                    "mission."
                },
            }
        ],
        "camp": False,
        "source_season": ["any"],
        "minimum_moons": 12,
        "actor_roles": ["warrior", "deputy", "leader"],
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "exposure": "heatwave",
        "mission_kind": "raid",
        "reciprocal_onset": True,
        "suppress_additional": True,
        "source_r_c": {
            "status": ["apprentice", "warrior", "leader", "deputy"],
            "trait": [
                "fierce",
                "bloodthirsty",
                "charismatic",
                "bold",
                "daring",
                "ambitious",
                "confident",
                "adventurous",
                "vengeful",
                "competitive",
                "rebellious",
                "flamboyant",
            ],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
    },
]

REVIEWED += [
    {
        "identifier": "multi_injury_multikitsunstroke1",
        "source_hash": "0b697780fb07b9c18ed677879cd08f58af1f3df9329d6d6ddb87a99f60df6a9b",
        "mode": "heat_kit_observed",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died after {PRONOUN/m_c/subject} snuck out of camp and got "
                    "sunstroke.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["kitten"],
            "trait": ["unruly", "impulsive", "know-it-all", "fearless"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Near the nursery entrance, m_c becomes weak and unsteady in the heat. r_c carries the "
        "kitten into the shade and brings water. m_c settles in a cool nest to recover from heat "
        "exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shade and rest after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": True,
        "source_season": ["leaf-fall", "newleaf", "greenleaf"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "maximum_moons": 5,
        "actor_roles": ["kitten"],
        "resting": True,
        "camp_helper": "adult",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
    },
    {
        "identifier": "dst_injury_o_c_n_sunstroke_anymultistatus2",
        "source_hash": "c872505ec4ab159f7a4967f4952820e57fad31a2891d449ff193028b525b5321",
        "mode": "heat_path_return",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died to sunstroke after o_c_n refused {PRONOUN/m_c/object} "
                    "water.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["hot_injury"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["any"],
            "status": [
                "apprentice",
                "deputy",
                "leader",
                "warrior",
                "medicine cat",
                "medicine cat apprentice",
            ],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "On the hot path near camp, m_c starts to sway and struggles to keep going. r_c helps "
        "{PRONOUN/m_c/object} back into shelter and brings water. The outing ends with m_c "
        "resting with heat exhaustion.",
        "injury": [{"cats": ["m_c"], "injuries": ["heat exhaustion"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from heat exhaustion that began during a heatwave.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shade and rest after "
                    "{PRONOUN/cat_from/subject} became unwell in the "
                    "heat."
                },
            }
        ],
        "camp": False,
        "source_season": ["any"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "exposure": "heatwave",
        "suppress_additional": True,
        "source_optional": {
            "other_clan": {"current_rep": ["hostile", "neutral"], "changed": -1}
        },
        "clear_other_clan": True,
        "activity_kinds": ["hunting", "border", "med"],
    },
]

REVIEWED += [
    {
        "identifier": "bch_injury_shivering_multiapprentice1",
        "source_hash": "da677e1ae386a6590db6a9b087257dde2d14c0f79ef35d6f43eceff2cbbf0b64",
        "mode": "cold_shore_mentor",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died after swimming through freezing water when dared by "
                    "r_c.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["respect"],
                    "amount": 15,
                    "log": {
                        "cats_from": "cat_from dared cat_to to swim in freezing "
                        "water alone, and cat_to actually did."
                    },
                }
            ],
        },
        "source_m_c": {
            "status": ["apprentice"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "A splash of icy seawater soaks m_c during an outing with r_c. The mentor ends the "
        "outing and helps the shivering apprentice back to camp to dry off and warm up.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {"cats": ["m_c"], "death": "m_c died from complications of cold exposure."}
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": False,
        "source_season": ["leaf-fall", "leaf-bare"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "source_r_c": {
            "age": ["any"],
            "status": ["any"],
            "trait": [
                "adventurous",
                "bold",
                "childish",
                "daring",
                "playful",
                "troublesome",
            ],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "activity_kinds": ["hunting", "border", "med"],
        "mentor_rescue": True,
        "actor_roles": ["apprentice"],
        "also_exposure": "saltwater",
    },
    {
        "identifier": "bch_injury_shivering_multiapprentice2",
        "source_hash": "2b530504b2648c1a3e31a834174db6f1ca81a3a2b09d6c0a2b17504f5d1764fb",
        "mode": "cold_shore_kit",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c died after swimming through freezing water when dared by "
                    "r_c.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
            "tags": ["clan:warrior"],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["respect"],
                    "amount": 15,
                    "log": {
                        "cats_from": "cat_from dared cat_to to swim out of camp "
                        "and was impressed when "
                        "{PRONOUN/cat_to/subject} actually tried."
                    },
                },
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["r_c"],
                    "values": ["trust", "comfort"],
                    "amount": -15,
                    "log": {
                        "cats_from": "cat_to dared cat_from to swim out of camp, "
                        "and cat_from almost drowned."
                    },
                },
            ],
        },
        "source_m_c": {
            "status": ["kitten"],
            "trait": ["daring", "impulsive", "attention-seeker"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "A wash of cold seawater reaches m_c near the camp entrance. r_c lifts the shivering "
        "kitten clear of the water and carries {PRONOUN/m_c/object} into shelter to dry off and "
        "warm up.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {"cats": ["m_c"], "death": "m_c died from complications of cold exposure."}
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["leaf-fall", "leaf-bare"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "source_r_c": {
            "status": ["kitten"],
            "trait": ["troublesome", "bossy", "bullying", "daring", "impulsive"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "resting": True,
        "camp_helper": "adult",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
        "actor_roles": ["kitten"],
        "maximum_moons": 5,
        "also_exposure": "saltwater",
    },
    {
        "identifier": "multi_injury_multikitfrostbite1",
        "source_hash": "94624bfdbbc47fecac3921a49b094b58d1f74e977d75fcd786097ab9d534793a",
        "mode": "cold_frost_kit",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred as a kit by frostbite.",
                    "death": "m_c died after {PRONOUN/m_c/subject} got frostbite sneaking "
                    "out of camp.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["frostbite"],
                    "scars": ["FROSTMITT", "FROSTSOCK", "NOPAW"],
                }
            ],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["kitten"],
            "trait": ["daring", "impulsive", "troublesome"],
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Near the camp entrance, r_c notices m_c shivering and sees pale, sore patches on "
        "{PRONOUN/m_c/poss} exposed skin. r_c carries the kitten into shelter, where the "
        "frostbite needs careful attention.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["frostbite"],
                "scars": ["FROSTMITT", "FROSTSOCK", "NOPAW"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from complications of frostbite.",
                "scar": "m_c was scarred by frostbite.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["leaf-fall", "leaf-bare"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "resting": True,
        "camp_helper": "adult",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
        "actor_roles": ["kitten"],
        "maximum_moons": 5,
    },
    {
        "identifier": "gen_injury_multifrostbite1",
        "source_hash": "6c305040a0236b23b0e60c257f8560acbda4f783a9b332371aab55fa8aa7bb10",
        "mode": "cold_frost_return",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by frostbite.",
                    "death": "m_c died after {PRONOUN/m_c/subject} got frostbite.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["frostbite"]}],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "dies": False,
            "gender": [],
        },
        "text": "Returning through the bitter cold with r_c, m_c has numb, painful patches of skin. The "
        "two reach shelter, where m_c can rest and receive care for frostbite.",
        "injury": [{"cats": ["m_c"], "injuries": ["frostbite"]}],
        "history": [
            {
                "cats": ["m_c"],
                "death": "m_c died from complications of frostbite.",
                "scar": "m_c was scarred by frostbite.",
            }
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": False,
        "source_season": ["leaf-fall", "leaf-bare"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "activity_kinds": ["hunting", "border", "med"],
    },
    {
        "identifier": "gen_death_freeze_leafbare1",
        "source_hash": "caaa329202cfd776d8f0ae0570ce7385c45465f5903dd2a0dcff5c1c9c2e03b0",
        "mode": "cold_snow_return",
        "source": {
            "history": [{"cats": ["m_c"], "death": "m_c froze to death."}],
            "injury": [],
            "tags": ["all_lives"],
            "relationships": [],
        },
        "source_m_c": {
            "dies": True,
            "age": ["any"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "The blizzard cuts short an outing with r_c. m_c is shivering and struggling against the "
        "snow, so r_c helps {PRONOUN/m_c/object} back to shelter for warmth and rest.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {"cats": ["m_c"], "death": "m_c died from complications of cold exposure."}
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": False,
        "source_season": ["leaf-bare"],
        "minimum_moons": 6,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "snow",
        "suppress_additional": True,
        "activity_kinds": ["hunting", "border", "med"],
    },
    {
        "identifier": "gen_death_freeze_leafbare2",
        "source_hash": "1a5726168ac34a682bf4967bfe90b2d9addc73c3c3aca162073714604d88ef80",
        "mode": "cold_camp_care",
        "source": {
            "history": [{"cats": ["m_c"], "death": "m_c froze to death."}],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "dies": True,
            "age": ["any"],
            "status": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "trait": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "Even in camp, the bitter cold leaves m_c huddled and shivering. r_c helps "
        "{PRONOUN/m_c/object} into a sheltered nest and stays nearby while {PRONOUN/m_c/subject} "
        "{VERB/m_c/warm/warms} up.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {"cats": ["m_c"], "death": "m_c died from complications of cold exposure."}
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["leaf-bare"],
        "minimum_moons": 12,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "resting": True,
        "camp_helper": "adult",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
        "actor_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
    },
    {
        "identifier": "gen_death_freeze_leafbarekit1",
        "source_hash": "d3b5b9e33525c3b4983ad69b7d89c7d50fa193be4fcc38642e5e5db67a2a388e",
        "mode": "cold_kit_care",
        "source": {
            "history": [{"cats": ["m_c"], "death": "m_c froze to death."}],
            "injury": [],
            "tags": [],
            "relationships": [],
        },
        "source_m_c": {
            "status": ["kitten"],
            "trait": ["daring", "impulsive", "attention-seeker", "troublesome"],
            "dies": True,
            "age": ["any"],
            "relationship_status": [],
            "skill": [],
            "not_skill": [],
            "not_trait": [],
            "backstory": [],
            "gender": [],
        },
        "text": "r_c notices m_c trembling in the cold nursery bedding. The adult moves the kitten into "
        "a sheltered nest and curls around {PRONOUN/m_c/object} for warmth.",
        "injury": [{"cats": ["m_c"], "injuries": ["shivering"]}],
        "history": [
            {"cats": ["m_c"], "death": "m_c died from complications of cold exposure."}
        ],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "comfort"],
                "amount": 5,
                "mutual": False,
                "log": {
                    "cats_from": "cat_to helped cat_from reach shelter and warmth after "
                    "{PRONOUN/cat_from/subject} suffered cold exposure."
                },
            }
        ],
        "tags": [],
        "camp": True,
        "source_season": ["leaf-bare"],
        "minimum_moons": 2,
        "clear_actor_traits": True,
        "clear_actor_skills": True,
        "clear_actor_relationships": True,
        "onset": True,
        "episode_family": "cold exposure",
        "onset_conditions": ["shivering", "frostbite"],
        "exposure": "ice",
        "suppress_additional": True,
        "resting": True,
        "camp_helper": "adult",
        "helper_roles": [
            "warrior",
            "deputy",
            "leader",
            "medicine cat",
            "mediator",
            "elder",
            "queen",
        ],
        "helper_minimum_moons": 12,
        "actor_roles": ["kitten"],
        "maximum_moons": 5,
    },
]

from .training_incidents import scenes as _training_scenes

REVIEWED.extend(_training_scenes())
from .camp_incidents import scenes as _camp_scenes

REVIEWED.extend(_camp_scenes())
from .camp_conflicts import scenes as _camp_conflict_scenes

REVIEWED.extend(_camp_conflict_scenes())
from .physical_incidents import scenes as _physical_scenes

REVIEWED.extend(_physical_scenes())
from .physical_incidents import fatal_scenes as _fatal_physical_scenes

REVIEWED.extend(_fatal_physical_scenes())
from .rescue_incidents import scenes as _rescue_scenes

REVIEWED.extend(_rescue_scenes())
from .coastal_incidents import scenes as _coastal_scenes

REVIEWED.extend(_coastal_scenes())

SCENES = {(scene["identifier"], scene["source_hash"]): scene for scene in REVIEWED}
IDS = frozenset(scene["identifier"] for scene in REVIEWED)
MARKER = "_ww_outdoor_incident_review"
RECEIPTS = "ww_outdoor_incidents"
ADULT_ROLES = (
    "warrior",
    "deputy",
    "leader",
    "medicine cat",
    "mediator",
    "elder",
    "queen",
)
WEEKLY_ABSENCE = "native.camp.absence.weekly_activities"
TRACKING_TRAITS = (
    "adventurous",
    "calm",
    "cold",
    "cunning",
    "responsible",
    "righteous",
    "sincere",
    "thoughtful",
    "wise",
)


def _scene(event):
    return SCENES.get((event.event_id, getattr(event, MARKER, None)))


def normalize(event):
    if not isinstance(event.text_template, str):
        return False
    digest = sha256(event.text_template.encode()).hexdigest()
    scene = SCENES.get((event.event_id, digest))
    if scene is None:
        return False
    if (
        event.m_c.get("dies") is not scene.get("source_m_c", {}).get("dies", False)
        or event.r_c != scene.get("source_r_c", {})
        or "source_m_c" in scene
        and event.m_c != scene["source_m_c"]
        or any(
            getattr(event, key, None) != scene["source"][key]
            for key in ("history", "injury", "tags", "relationships")
        )
        or any(
            getattr(event, key, None) != scene.get("source_optional", {}).get(key)
            for key in scene.get("source_optional", {})
        )
        or any(
            getattr(event, key, None)
            for key in (
                "sub_type",
                "new_cat_attributes",
                "new_accessory",
                "new_gender",
                "outsider",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
                "faith_effect",
            )
            if key not in scene.get("source_optional", {})
        )
    ):
        return False
    if scene["mode"] == "tracking":
        if event.m_c.get("trait") != list(TRACKING_TRAITS):
            return False
        event.m_c = dict(event.m_c, trait=[])
    if "source_season" in scene:
        if event.season != scene["source_season"]:
            return False
        event.season = ["any"]
    event.m_c = dict(event.m_c, dies=bool(scene.get("fatal")))
    if scene.get("mission_kind"):
        event.sub_type = []
        event.other_clan = {}
        event.location = ["any"]
    if scene.get("clear_other_clan"):
        event.other_clan = {}
    if scene.get("clear_actor_traits"):
        event.m_c = dict(event.m_c, trait=[])
    if scene.get("clear_actor_skills"):
        event.m_c = dict(event.m_c, skill=[])
    if scene.get("clear_actor_relationships"):
        event.m_c = dict(event.m_c, relationship_status=[])
    if scene.get("camp_helper") and not scene.get("preserve_partner"):
        event.r_c = dict(deepcopy(event.m_c), **event.r_c)
        event.r_c = dict(
            event.r_c,
            age=["any"],
            status=list(scene["helper_roles"]),
            trait=[],
            relationship_status=[],
            dies=False,
        )
        if scene.get("independent_helper"):
            event.r_c = dict(
                event.r_c, skill=[], not_skill=[], not_trait=[], backstory=[], gender=[]
            )
    if scene.get("mentor_rescue"):
        event.m_c = dict(event.m_c, trait=[], relationship_status=[], skill=[])
    event.text = event.text_template = scene["text"]
    for key in ("history", "injury", "relationships"):
        setattr(event, key, deepcopy(scene[key]))
    if "tags" in scene:
        event.tags = deepcopy(scene["tags"])
    if not scene.get("camp") and not scene.get("preserve_partner"):
        event.r_c = dict(
            deepcopy(event.m_c),
            age=["young adult", "adult", "senior adult", "senior"],
            status=list(ADULT_ROLES),
            trait=[],
            skill=[],
            dies=False,
        )
    if scene.get("apprentice_companion"):
        from .rescue_incidents import APPRENTICES

        event.r_c = dict(
            event.r_c,
            age=["adolescent", "young adult", "adult", "senior adult", "senior"],
            status=[*ADULT_ROLES, *APPRENTICES],
            trait=[],
            skill=[],
            dies=False,
        )
    setattr(event, MARKER, digest)
    return True


def _apprentice(cat):
    return "apprentice" in rank(cat)


def _tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def _present(cat, owner, game, *, recorded=False, resting=False):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        or not cat.in_camp
        or not resting
        and cat.not_working()
    ):
        return False
    group = current_group(cat, game.clan)
    if group is None or cat.status.is_lost(group):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if not recorded:
        return away is None or not away(cat)

    callbacks = getattr(game, "_ww_optional_callbacks", {})
    return not any(
        check(cat)
        for name, check in callbacks.items()
        if name != WEEKLY_ABSENCE
        and (
            name == "native.camp.away_on_journey"
            or name.startswith("native.camp.absence.")
        )
    )


def _outing(scene, actor, companion, game):
    kinds = scene.get("activity_kinds")
    if not _apprentice(actor) and kinds is None:
        return {}
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.weekly-activities"
    scheduled = runtime is not None and capability in runtime.capabilities
    if (
        _apprentice(actor)
        and str(getattr(actor, "mentor", None)) != str(companion.ID)
        and not (scheduled and scene.get("apprentice_companion"))
    ):
        return None
    if not scheduled:
        return {}
    evidence = "the-warriors-path.outdoor-context"
    if evidence not in runtime.capabilities:
        return None
    if kinds is not None:
        options = dict(kinds=kinds)
        if scene.get("apprentice_companion"):
            options["allow_joined"] = True
        if scene.get("activity_focuses"):
            options["focuses"] = scene["activity_focuses"]
        return runtime.get(evidence)(actor, companion, game, **options)
    return runtime.get(evidence)(
        actor, companion, game, tracking=scene["mode"] == "tracking"
    )


def _receipts(cat):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    rows = (beginning or {}).get(RECEIPTS, [])
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or not isinstance(row.get("episode"), str)
        for row in rows
    ):
        return None
    return rows


def _onset_family(scene):
    if scene and scene.get("episode_family"):
        return scene["episode_family"]
    if not scene or not scene.get("onset"):
        return None
    names = {name for block in scene["injury"] for name in block["injuries"]}
    return "heat illness" if names & HEAT_ILLNESSES else ",".join(sorted(names))


def _episode(actor, outing, game, scene=None):
    if scene and scene.get("exposure") == "wildfire":
        from .fire_context import episode

        row = episode(game, current_group(actor, game.clan))
        return (
            "wildfire|"
            + row["world"]
            + "|"
            + row["group"]
            + "|"
            + str(row["tick"])
            + "|"
            + str(actor.ID)
        )
    family = _onset_family(scene)
    if family is not None:
        return (
            "camp_condition|"
            + str(actor.ID)
            + "|"
            + family
            + "|week:"
            + str(_tick(game))
        )
    return (
        "outdoor|"
        + str(actor.ID)
        + "|"
        + (outing["id"] if outing else "week:" + str(_tick(game)))
    )


def _seen_episode(scene, actor, outing, game, rows):
    family = _onset_family(scene)
    key = _episode(actor, outing, game, scene)
    legacy = _episode(actor, {}, game)
    for row in rows:
        previous = SCENES.get((row.get("source"), row.get("source_hash")))
        previous_family = _onset_family(previous)
        if family is None:
            if row["episode"] == key and previous_family is None:
                return True
        elif (
            row["episode"] == key
            or row["episode"] == legacy
            and previous_family == family
        ):
            return True
    return False


def _environment(scene, actor, game, outing):
    if scene.get("coastal_kind"):
        from .coastal_incidents import environment

        return environment(scene, actor, game, outing)
    if scene.get("physical_kind"):
        from .physical_incidents import environment

        return environment(scene, actor, game, outing)
    if scene.get("mission_kind"):
        return (
            dict(
                requirement="heatwave",
                mission=outing["id"],
                conditions=deepcopy(outing["heat_conditions"]),
            )
            if outing
            else None
        )
    required = scene.get("exposure")
    if required == "heatwave":
        value = ground_conditions.heat_evidence(actor, game, outing)
        if value is not None and scene.get("biome"):
            territory = ground_conditions.evidence(scene["biome"], actor, game, outing)
            if territory is None:
                return None
            value["territory"] = territory
        return value
    if required == "wildfire":
        from .fire_context import evidence

        return evidence(actor, game)
    value = (
        {}
        if required is None
        else ground_conditions.evidence(required, actor, game, outing)
    )
    if value is not None and scene.get("war_training"):
        from .clan_wars import active

        war = active(game.clan, current_group(actor, game.clan))
        if war is None:
            return None
        value["war_opponent"] = war.opponent
    if value is not None and scene.get("also_exposure"):
        extra = ground_conditions.evidence(scene["also_exposure"], actor, game, outing)
        if extra is None:
            return None
        value["additional"] = extra
    return value


def _conflicting_onset(scene, actor):
    return any(
        name in getattr(actor, field, {})
        for field in ("illnesses", "injuries")
        for name in scene.get("onset_conditions", ())
    )


def _camp_context(scene, actor, owner, game, helper=None):
    supervised_climb = (
        scene.get("supervised_climb") and actor is not None and _apprentice(actor)
    )
    if (
        not scene.get("after_training")
        and not scene.get("camp_work")
        and not supervised_climb
    ):
        return {}
    if actor is None:
        return None
    if scene.get("after_training") or supervised_climb:
        teacher = owner.all_cats.get(str(getattr(actor, "mentor", None)))
        if (
            teacher is None
            or rank(teacher) not in ("warrior", "deputy", "leader")
            or current_group(teacher, game.clan) != current_group(actor, game.clan)
        ):
            return None
        lesson = dict(mode="training", activity_kinds=["training"])
        if supervised_climb:
            lesson["activity_focuses"] = ["Footwork"]
        outing = _outing(lesson, actor, teacher, game)
        return (
            outing
            if outing is not None
            and _present(teacher, owner, game, recorded=bool(outing))
            else None
        )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if (
        runtime is None
        or "the-warriors-path.weekly-activities" not in runtime.capabilities
    ):
        return {}
    capability = "the-warriors-path.camp-work-context"
    return (
        runtime.get(capability)(actor, helper, game)
        if capability in runtime.capabilities
        else None
    )


def _camp(scene, actor, owner, game):
    outing = _camp_context(scene, actor, owner, game)
    if (
        actor is None
        or actor.moons < scene.get("minimum_moons", 2)
        or rank(actor) == "newborn"
        or scene.get("maximum_moons") is not None
        and actor.moons > scene["maximum_moons"]
        or scene.get("actor_roles")
        and rank(actor) not in scene["actor_roles"]
        or scene.get("actor_ages")
        and str(getattr(actor, "age", "")) not in scene["actor_ages"]
        or scene.get("requires_condition")
        and scene["requires_condition"] not in getattr(actor, "injuries", {})
        and scene["requires_condition"] not in getattr(actor, "illnesses", {})
        or outing is None
        or not _present(
            actor,
            owner,
            game,
            recorded=bool(outing),
            resting=scene.get("resting", False),
        )
        or _environment(scene, actor, game, outing) is None
        or _onset_family(scene) == "heat illness"
        and heat_illness_active(actor)
        or _conflicting_onset(scene, actor)
        or scene.get("onset")
        and any(
            name in getattr(actor, "injuries", {})
            or name in getattr(actor, "illnesses", {})
            for block in scene["injury"]
            for name in block["injuries"]
        )
    ):
        return False
    rows = _receipts(actor)
    return rows is not None and not _seen_episode(scene, actor, outing, game, rows)


def _camp_partner(scene, actor, helper, owner, game):
    if not scene.get("camp_helper"):
        return helper is None
    outing = _camp_context(scene, actor, owner, game, helper)
    if (
        helper is None
        or helper is actor
        or helper.moons < scene["helper_minimum_moons"]
        or scene.get("helper_maximum_moons") is not None
        and helper.moons > scene["helper_maximum_moons"]
        or outing is None
        or rank(helper) not in scene["helper_roles"]
        or not _present(
            helper, owner, game, recorded=bool(outing), resting=scene.get("ward", False)
        )
        or current_group(helper, game.clan) != current_group(actor, game.clan)
    ):
        return False
    if (
        scene.get("camp_work")
        and _apprentice(actor)
        and str(getattr(actor, "mentor", None)) != str(helper.ID)
    ):
        return False
    if (
        scene.get("supervised_climb")
        and _apprentice(actor)
        and str(getattr(actor, "mentor", None)) != str(helper.ID)
    ):
        return False
    if scene.get("camp_argument"):
        from .camp_conflicts import opponents

        if not opponents(actor, helper, owner, game):
            return False
    if scene["camp_helper"] == "mentor" and str(getattr(actor, "mentor", None)) != str(
        helper.ID
    ):
        return False
    if scene["camp_helper"] == "healer":
        check = getattr(
            getattr(helper, "skills", None), "meets_skill_requirement", None
        )
        if check is None or not check("HEALER", 2):
            return False
    if scene.get("after_training") or scene.get("camp_work"):
        rows = _receipts(actor)
        if rows is None or _seen_episode(scene, actor, outing, game, rows):
            return False
    return True


def _pair(scene, actor, companion, owner, game):
    pupil = (
        scene.get("apprentice_companion")
        and companion is not None
        and _apprentice(companion)
    )
    if (
        actor is None
        or companion is None
        or actor is companion
        or actor.moons < 6
        or companion.moons < (6 if pupil else 12)
        or not pupil
        and rank(companion) not in ADULT_ROLES
        or current_group(actor, game.clan) != current_group(companion, game.clan)
        or not _apprentice(actor)
        and (actor.moons < 12 or rank(actor) not in ADULT_ROLES)
    ):
        return None
    if pupil:
        runtime = getattr(game, "_wilder_worlds_runtime", None)
        scheduled = "the-warriors-path.weekly-activities" in getattr(
            runtime, "capabilities", ()
        )
        if (
            _apprentice(actor)
            or not scheduled
            and str(getattr(companion, "mentor", None)) != str(actor.ID)
        ):
            return None
    if (
        scene.get("actor_roles")
        and rank(actor) not in scene["actor_roles"]
        or scene.get("minimum_moons")
        and actor.moons < scene["minimum_moons"]
        or _onset_family(scene) == "heat illness"
        and heat_illness_active(actor)
        or _conflicting_onset(scene, actor)
        or scene.get("reciprocal_onset")
        and heat_illness_active(companion)
    ):
        return None
    if any(
        name in getattr(companion, field, {})
        for field in ("illnesses", "injuries")
        for name in scene.get("companion_conditions", ())
    ):
        return None
    if scene["mode"] == "tracking" and not _apprentice(actor):
        return None
    if scene.get("mentor_rescue") and not _apprentice(actor):
        return None
    if scene.get("training"):
        from .training_incidents import WARRIORS

        if rank(companion) not in WARRIORS:
            return None
    if scene.get("mission_kind"):
        from .mission_heat import context

        outing = context(scene["mission_kind"], actor, companion, owner, game)
    else:
        outing = (
            _outing(scene, companion, actor, game)
            if pupil
            else _outing(scene, actor, companion, game)
        )
    if (
        outing is None
        or not _present(actor, owner, game, recorded=bool(outing))
        or not _present(companion, owner, game, recorded=bool(outing))
        or _environment(scene, actor, game, outing) is None
    ):
        return None
    rows = _receipts(actor)
    if rows is None or _seen_episode(scene, actor, outing, game, rows):
        return None
    if scene.get("reciprocal_onset") or scene.get("companion_incident"):
        partner_rows = _receipts(companion)
        if partner_rows is None or _seen_episode(
            scene, companion, outing, game, partner_rows
        ):
            return None
    return outing


def allowed(event, actor, owner, game):
    if event.event_id not in IDS:
        return True
    scene = _scene(event)
    if (
        scene is None
        or event.text_template != scene["text"]
        or event.m_c.get("dies") is not bool(scene.get("fatal"))
        or "tags" in scene
        and event.tags != scene["tags"]
        or any(
            getattr(event, key, None) != scene[key]
            for key in ("history", "injury", "relationships")
        )
    ):
        return False
    if actor is None:
        return False
    if scene.get("clear_other_clan") and event.other_clan:
        return False
    if scene.get("mission_kind"):
        from .mission_heat import ACTIVE

        if (
            event.sub_type
            or event.other_clan
            or event.location != ["any"]
            or not getattr(game, ACTIVE, None)
        ):
            return False
    if scene.get("classic_only") and getattr(game.clan, "game_mode", None) != "classic":
        return False
    if scene.get("camp"):
        return _camp(scene, actor, owner, game) and (
            not scene.get("camp_helper")
            or any(
                _camp_partner(scene, actor, other, owner, game)
                for other in owner.all_cats.values()
            )
        )
    return any(
        _pair(scene, actor, other, owner, game) is not None
        for other in owner.all_cats.values()
    )


def partner_allowed(event, actor, companion, owner, game):
    if event.event_id not in IDS:
        return True
    scene = _scene(event)
    if scene is not None and scene.get("camp"):
        return _camp(scene, actor, owner, game) and _camp_partner(
            scene, actor, companion, owner, game
        )
    return scene is not None and _pair(scene, actor, companion, owner, game) is not None


def candidates(event, pool, actor, owner, game):
    if event.event_id not in IDS:
        return pool
    return [cat for cat in pool if partner_allowed(event, actor, cat, owner, game)]


def execute(event, owner, game, native, *args, **kwargs):
    if event.event_id not in IDS:
        return native(*args, **kwargs)
    if not allowed(event, event.main_cat, owner, game) or not partner_allowed(
        event, event.main_cat, event.random_cat, owner, game
    ):
        return None
    scene = _scene(event)
    outing = (
        _camp_context(scene, event.main_cat, owner, game, event.random_cat)
        if scene.get("camp")
        else _pair(scene, event.main_cat, event.random_cat, owner, game)
    )
    environment = _environment(scene, event.main_cat, game, outing)
    event.types[:] = [kind for kind in event.types if kind != "birth_death"]
    category = scene.get("category", "health")
    if category == "misc":
        event.types[:] = [kind for kind in event.types if kind != "health"]
    if category not in event.types:
        event.types.append(category)
    for extra in scene.get("secondary_categories", ()):
        if extra not in event.types:
            event.types.append(extra)
    before = len(game.cur_events_list)
    if scene.get("mission_kind") or scene.get("war_training"):
        from .clan_relations import groups

        target = groups(game.clan)[
            outing["target"]
            if scene.get("mission_kind")
            else environment["war_opponent"]
        ]
        if args:
            args = (target, *args[1:])
            kwargs.pop("other_clan", None)
        else:
            kwargs["other_clan"] = target
    before_cold = event.main_cat.injuries.get("shivering")
    result = native(*args, **kwargs)
    if len(game.cur_events_list) > before:
        from .cold_recovery import SOURCES as cold_sources, record as record_cold

        if event.event_id in cold_sources:
            record_cold(
                event.main_cat,
                game,
                event.event_id,
                before_cold,
                environment["conditions"],
            )
        row = dict(
            episode=_episode(event.main_cat, outing, game, scene),
            source=event.event_id,
            source_hash=getattr(event, MARKER),
            actor=event.main_cat.ID,
            companion=event.random_cat.ID if event.random_cat is not None else None,
            reported_tick=_tick(game),
            outing=deepcopy(outing),
        )
        if scene.get("exposure"):
            row["ground_conditions"] = deepcopy(environment)
        if scene.get("camp_argument"):
            row["argument_opponent"] = event.new_cats[0][0].ID
        if scene.get("war_training"):
            row["war_opponent"] = environment["war_opponent"]
        if scene.get("lesson"):
            row["lesson"] = scene["lesson"]
        if event.main_cat.history.beginning is None:
            event.main_cat.history.beginning = {}
        event.main_cat.history.beginning.setdefault(RECEIPTS, []).append(row)
        notice = game.cur_events_list[-1]
        if scene.get("camp_argument"):
            from .camp_conflicts import capture

            capture(row, notice, owner, game)
        notice._ww_event_unknown_fields = {
            **getattr(notice, "_ww_event_unknown_fields", {}),
            "ww_outdoor_incident": deepcopy(row),
        }
        if scene.get("reciprocal_onset") or scene.get("companion_incident"):
            partner = event.random_cat
            partner_row = dict(
                deepcopy(row),
                episode=_episode(partner, outing, game, scene),
                actor=partner.ID,
                companion=event.main_cat.ID,
            )
            if scene.get("companion_incident"):
                partner_row["survived"] = not partner.dead
            if partner.history.beginning is None:
                partner.history.beginning = {}
            partner.history.beginning.setdefault(RECEIPTS, []).append(partner_row)
            notice._ww_event_unknown_fields["ww_outdoor_companion_incident"] = deepcopy(
                partner_row
            )
    return result


def bind_existing(event, owner, game, choose):

    from .camp_conflicts import bind

    return bind(event, owner, game, choose)

from copy import deepcopy
from hashlib import sha256

from .hearing_jurisdiction import current_group
from .services import optional_callback, rank


REVIEWED = [
    {
        "identifier": "gen_death_owl_anylead3",
        "source_hash": "f97482020f4a815f474823a7c23f026dfa22b600e0d9a0167018bcb669e3b558",
        "mode": "young_owl",
        "source": {
            "history": [{"cats": ["m_c"], "death": "m_c was carried away by an owl."}],
            "injury": [],
            "tags": ["no_body"],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": True,
        },
        "text": "An owl swoops into the open part of camp. m_c scrambles toward shelter, but its talons catch "
        "{PRONOUN/m_c/object} before {PRONOUN/m_c/subject} {VERB/m_c/pull/pulls} free.",
        "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping an owl attack near camp.",
                "death": "m_c died from wounds received in an owl attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "gen_death_owl_any1",
        "source_hash": "b2f25660d4aeb01b78307c0f3df3ae6d475ff4be837afe9381d8d65e3e15dafe",
        "mode": "warning_owl",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was grabbed by an owl, never to be seen again.",
                }
            ],
            "injury": [],
            "tags": ["no_body"],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["comfort"],
                    "amount": -10,
                    "log": {
                        "cats_from": "cat_from was too slow to save cat_to from an owl."
                    },
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": True,
        },
        "text": "r_c spots an owl diving into camp and yowls a warning. m_c reaches shelter, though the bird "
        "catches {PRONOUN/m_c/object} with its talons along the way.",
        "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping an owl attack near camp.",
                "death": "m_c died from wounds received in an owl attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["comfort"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_from warned cat_to about an owl and saw "
                    "{PRONOUN/cat_to/object} reach shelter."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "gen_death_hawk_any2",
        "source_hash": "2724a7cc7cf9a70e3e5f8cd7659cb50b015985db709207c13d4d3c07c242af89",
        "mode": "rescue_hawk",
        "source": {
            "history": [
                {"cats": ["m_c"], "death": "m_c died defending r_c from a hawk."}
            ],
            "injury": [],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["like", "trust", "respect"],
                    "amount": 30,
                    "log": {"cats_from": "cat_to died defending cat_from from a hawk."},
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": True,
        },
        "text": "A hawk dives toward r_c in camp. m_c drives it back, taking a few scrapes before both cats reach "
        "shelter.",
        "injury": [{"cats": ["m_c"], "injuries": ["scrapes"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scraped while shielding r_c from a hawk.",
                "death": "",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["like", "trust", "respect"],
                "amount": 30,
                "log": {
                    "cats_from": "cat_to shielded cat_from from a hawk and helped "
                    "{PRONOUN/cat_from/object} reach shelter."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "gen_death_eagle_anylead3",
        "source_hash": "da181d80dfcc716907b9fbb4090c520cc817cf7d14c665a7273da6689696c50c",
        "mode": "young_eagle",
        "source": {
            "history": [
                {"cats": ["m_c"], "death": "m_c was carried away by an eagle."}
            ],
            "injury": [],
            "tags": ["no_body"],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": True,
        },
        "text": "An eagle swoops low over camp. m_c breaks free of its talons and gets beneath shelter, wounded "
        "but alive.",
        "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping an eagle attack near camp.",
                "death": "m_c died from wounds received in an eagle attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "gen_death_hawk_any2",
        "source_hash": "2cad93d4d4dcb104150588fc655078dface48acf2ed878fbcffc5ae9eecc662d",
        "mode": "young_hawk",
        "source": {
            "history": [{"cats": ["m_c"], "death": "m_c was taken by a hawk."}],
            "injury": [],
            "tags": ["no_body"],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": True,
        },
        "text": "A hawk dives into camp. m_c struggles free of its talons and reaches shelter with wounds that "
        "need care.",
        "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping a hawk attack near camp.",
                "death": "m_c died from wounds received in a hawk attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "dst_injury_hawk1",
        "source_hash": "83542c90721940cd3b527e06459393df1d9f690f24b95e9182016557fb80beb5",
        "mode": "ground_hawk",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred while persuading a hawk that cats make bad prey.",
                    "death": "The wounds from a hawk attack eventually killed m_c.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["beak bite"]}],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "A hawk lands near camp with prey. When m_c approaches, it strikes with its beak before "
        "{PRONOUN/m_c/subject} {VERB/m_c/back/backs} away.",
        "injury": [{"cats": ["m_c"], "injuries": ["beak bite"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred when a hawk struck {PRONOUN/m_c/object} with its beak.",
                "death": "m_c died from wounds received when a hawk defended its catch.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "dst_injury_clawwound_anymultiagestatustraitnotfighter1",
        "source_hash": "38c74187b55efe0c825467d3b05c12c73bf265eb53716b0ee15a2bce7a469467",
        "mode": "ground_owl",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by a burrowing owl.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after fighting a burrowing "
                    "owl.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["beak bite"]}],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "At the edge of camp, m_c corners a burrowing owl. The bird pecks at {PRONOUN/m_c/object} until "
        "{PRONOUN/m_c/subject} {VERB/m_c/back/backs} off and lets it escape.",
        "injury": [{"cats": ["m_c"], "injuries": ["beak bite"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while cornering a burrowing owl.",
                "death": "m_c died from wounds received after cornering a burrowing owl.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "dst_injury_mangledtail_anynotskillfighter1",
        "source_hash": "81747b70afeda34bae73fd8e23532af0259325405f13ea2858b586b2bc723757",
        "mode": "tail_owl",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by a great horn owl's ambush.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after {PRONOUN/m_c/subject} "
                    "{VERB/m_c/were/was} hurt by a great horn owl's ambush.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["mangled tail"],
                    "scars": ["HALFTAIL", "MANTAIL", "NOTAIL", "TAILSCAR"],
                }
            ],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "A horned owl strikes m_c's tail as {PRONOUN/m_c/subject} {VERB/m_c/duck/ducks} under cover. m_c "
        "pulls free, leaving the tail badly torn.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["mangled tail"],
                "scars": ["HALFTAIL", "MANTAIL", "NOTAIL", "TAILSCAR"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c's tail was scarred by a horned owl's talons.",
                "death": "m_c died from wounds received while escaping a horned owl's talons.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "fst_injury_clawwound_anymultistatus1",
        "source_hash": "0341da7efa4d429a0925f4aa7fcb3c60a71567350c8604f7d1b8c56534d15584",
        "mode": "owl_escape",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred after an owl tried to carry {PRONOUN/m_c/object} off.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after an owl tried to carry "
                    "{PRONOUN/m_c/object} off.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["claw-wound", "mangled leg", "mangled tail"],
                }
            ],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "In camp, an owl catches m_c in its talons. m_c wrestles free and reaches shelter, badly hurt.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["claw-wound", "mangled leg", "mangled tail"]}
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping an owl's talons near camp.",
                "death": "m_c died from injuries received while escaping an owl's talons.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "mtn_new_cat_eagle",
        "source_hash": "b6984159104e37d202ca102aaa3c16b3a7bd6423312595e5ab2f65f024a5bbde",
        "mode": "loner_fall",
        "source": {
            "history": [
                {
                    "cats": ["n_c:0"],
                    "scar": "m_c was scarred after {PRONOUN/m_c/subject} {VERB/m_c/were/was} dropped "
                    "by an eagle.",
                    "death": "m_c died after {PRONOUN/m_c/subject} {VERB/m_c/were/was} dropped by an "
                    "eagle.",
                }
            ],
            "injury": [{"cats": ["n_c:0"], "injuries": ["blunt_force_injury"]}],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["n_c:0"],
                    "mutual": True,
                    "values": ["comfort", "like"],
                    "amount": 5,
                    "log": {
                        "cats_from": "m_c found n_c:0 after an eagle attack and rushed "
                        "{PRONOUN/n_c:0/object} back to camp for treatment."
                    },
                },
                {
                    "cats_from": ["n_c:0"],
                    "cats_to": ["m_c"],
                    "values": ["trust"],
                    "amount": 10,
                    "log": {
                        "cats_from": "n_c:0 will always be grateful to m_c for saving "
                        "{PRONOUN/n_c:0/poss} life."
                    },
                },
            ],
            "new_cat_attributes": [["exists", "loner"]],
            "outsider": {"current_rep": ["welcoming"], "changed": 1},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "m_c and r_c find an injured loner below a rocky ledge. n_c:0 tells them that an eagle's swoop "
        "startled {PRONOUN/n_c:0/object} into falling. The loner asks to join c_n, and the two Clanmates "
        "bring {PRONOUN/n_c:0/object} back to camp for care.",
        "injury": [{"cats": ["n_c:0"], "injuries": ["blunt_force_injury"]}],
        "history": [
            {
                "cats": ["n_c:0"],
                "scar": "m_c was scarred by injuries sustained in a fall from a rocky ledge.",
                "death": "m_c died from injuries sustained in a fall from a rocky ledge.",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["m_c", "r_c"],
                "cats_to": ["n_c:0"],
                "mutual": True,
                "values": ["comfort", "like"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_from and cat_to remember the help given after a fall near a "
                    "rocky ledge."
                },
            },
            {
                "cats_from": ["n_c:0"],
                "cats_to": ["m_c", "r_c"],
                "values": ["trust"],
                "amount": 10,
                "log": {
                    "cats_from": "cat_to brought cat_from back to camp after a fall near a rocky "
                    "ledge."
                },
            },
        ],
        "supplies": [],
    },
    {
        "identifier": "dst_misc_freshkill_anystolen1",
        "source_hash": "67f4971adbf92c1368967d7a9e2a1e822802941eaa79342737b07c64ce584608",
        "mode": "food",
        "source": {
            "history": [],
            "injury": [],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [
                {"type": "freshkill", "trigger": ["excess"], "adjust": "reduce_half"}
            ],
            "paired": False,
            "dies": False,
        },
        "text": "A hawk snatches a small piece of prey from the fresh-kill pile and flies off.",
        "injury": [],
        "history": [],
        "tags": [],
        "relationships": [],
        "supplies": [
            {"type": "freshkill", "trigger": ["excess"], "adjust": "reduce_1"}
        ],
    },
    {
        "identifier": "dst_injury_kitten_eagle1",
        "source_hash": "b0c56019e9a1d306b53aecf65213075cb42a833560de8d6d90786708f33c9bdc",
        "mode": "kit_eagle_impact",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "Not many cats can claim they fought an eagle as a kitten, but m_c's scars "
                    "are proof of it.",
                    "death": "Though {PRONOUN/m_c/subject} escaped an eagle attack, the consequences "
                    "still took m_c's life.",
                }
            ],
            "injury": [
                {"cats": ["m_c"], "injuries": ["blunt_force_injury"]},
                {"cats": ["m_c"], "injuries": ["scrapes"]},
                {"cats": ["m_c"], "injuries": ["bruises"]},
                {"cats": ["m_c"], "injuries": ["torn pelt"]},
            ],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "A golden eagle swoops at m_c beside camp, knocking {PRONOUN/m_c/object} against the rocks. m_c "
        "twists free of its talons and crawls beneath cover. The Clan brings the injured kit to the "
        "medicine den.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["blunt_force_injury"]},
            {"cats": ["m_c"], "injuries": ["scrapes"]},
            {"cats": ["m_c"], "injuries": ["bruises"]},
            {"cats": ["m_c"], "injuries": ["torn pelt"]},
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred after an eagle knocked {PRONOUN/m_c/object} against rocks near camp.",
                "death": "m_c died from injuries sustained when an eagle knocked {PRONOUN/m_c/object} against "
                "rocks near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "multi_injury_anykithawk1",
        "source_hash": "3e864db52ba7cbb30c6313689693c7324319d474f410cfff8a9d6345c281c1bc",
        "mode": "kit_hawk_rescue",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred as a kit, when a hawk tried to carry {PRONOUN/m_c/object} "
                    "off.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after a hawk tried to carry "
                    "{PRONOUN/m_c/object} off.",
                }
            ],
            "injury": [
                {"cats": ["m_c"], "injuries": ["claw-wound"], "scars": ["BACK", "TWO"]}
            ],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["trust", "respect"],
                    "amount": 30,
                    "log": {
                        "cats_from": "cat_to saved cat_from's life when a hawk tried to "
                        "carry {PRONOUN/cat_from/object} off."
                    },
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": False,
        },
        "text": "A hawk seizes m_c near the edge of camp. r_c drives the bird away, and the injured kit is brought "
        "to shelter for care.",
        "injury": [
            {"cats": ["m_c"], "injuries": ["claw-wound"], "scars": ["BACK", "TWO"]}
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a hawk's talons near camp.",
                "death": "m_c died from wounds received in a hawk attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "mutual": False,
                "values": ["trust", "respect"],
                "amount": 30,
                "log": {
                    "cats_from": "cat_to drove off the hawk that had seized cat_from near camp."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "multi_injury_anybrokenbone1",
        "source_hash": "a744851043623785808d9919dce95fb1d80d60324757a4c7c1e01fc0b81ab37a",
        "mode": "kit_eagle_bone",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred after an eagle grabbed {PRONOUN/m_c/object}.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after an eagle grabbed "
                    "{PRONOUN/m_c/object}.",
                }
            ],
            "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "An eagle strikes m_c beside camp, knocking the kit against a stone. m_c escapes beneath cover, "
        "but the impact has broken a bone.",
        "injury": [{"cats": ["m_c"], "injuries": ["broken bone"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred after an eagle knocked {PRONOUN/m_c/object} against rocks near camp.",
                "death": "m_c died from injuries sustained when an eagle knocked {PRONOUN/m_c/object} against "
                "rocks near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "multi_injury_clawwound_any1",
        "source_hash": "fd316cc041943ffa5b36f6b6bc7826755d55125ee8b4c6e09ade82437f7dab5a",
        "mode": "camp_eagle_wound",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by an eagle.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after fighting an eagle.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["claw-wound"],
                    "scars": ["BACK", "HINDLEG", "ONE", "TWO"],
                }
            ],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "An eagle swoops at m_c near camp. m_c scrambles beneath cover, but its talons leave wounds that "
        "need care.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["claw-wound"],
                "scars": ["BACK", "HINDLEG", "ONE", "TWO"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred while escaping an eagle's talons near camp.",
                "death": "m_c died from wounds received in an eagle attack near camp.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "dst_injury_anykithawk1",
        "source_hash": "2bcd3efdeffca7409cfccf54fd89380a30e02a70d4355258646c3dcd79d2dcf5",
        "mode": "kit_hawk_scramble",
        "source": {
            "history": [],
            "injury": [
                {"cats": ["m_c"], "injuries": ["dislocated joint"]},
                {"cats": ["m_c"], "injuries": ["scrapes"]},
                {"cats": ["m_c"], "injuries": ["bruises"]},
            ],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["trust", "respect"],
                    "amount": 20,
                    "log": {
                        "cats_from": "cat_to saved cat_from from a red-tailed hawk."
                    },
                },
                {
                    "cats_from": ["some_clan"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["respect"],
                    "amount": 5,
                    "log": {
                        "cats_from": "cat_from heard about how cat_to saved m_c from a "
                        "red-tailed hawk."
                    },
                },
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": False,
        },
        "text": "A red-tailed hawk swoops low toward m_c in camp. r_c ushers the kit beneath cover and drives the "
        "bird away. In the scramble, m_c scrapes {PRONOUN/m_c/poss} paws.",
        "injury": [{"cats": ["m_c"], "injuries": ["scrapes"]}],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c scraped {PRONOUN/m_c/poss} paws while reaching cover from a hawk.",
                "death": "",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["m_c"],
                "cats_to": ["r_c"],
                "values": ["trust", "respect"],
                "amount": 10,
                "log": {
                    "cats_from": "cat_to guided cat_from beneath cover as a hawk swooped into "
                    "camp."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "dst_injury_clawwound_anymultiagestatustraitnotfighterothercat1",
        "source_hash": "3ffb60f315b670c6fd78bbdf96e151302ef925f14719af4efa3506d70a088875",
        "mode": "hawk_intercept",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by a hawk while rescuing r_c.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after saving r_c from a hawk.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["claw-wound"],
                    "scars": ["BACK", "HINDLEG", "TAILBASE"],
                }
            ],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "values": ["trust", "respect"],
                    "amount": 20,
                    "log": {
                        "cats_from": "cat_to rescued cat_from from a red-tailed hawk."
                    },
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": False,
        },
        "text": "m_c darts between r_c and a red-tailed hawk diving into camp. A talon catches m_c's flank before "
        "the bird veers away and both cats reach cover.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["claw-wound"],
                "scars": ["BACK", "HINDLEG", "TAILBASE"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a hawk's talons while shielding r_c near camp.",
                "death": "m_c died from wounds received while shielding r_c from a hawk near camp.",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["trust", "respect"],
                "amount": 20,
                "log": {
                    "cats_from": "cat_to shielded cat_from from a hawk until "
                    "{PRONOUN/cat_from/subject} reached cover."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "gen_injury_clawwound_anymultiagestatustraitnotfighter1",
        "source_hash": "4a36345da9a79888dd0f0a000ea1555da73bb9dc52640940130bfcf3132fafb5",
        "mode": "hawk_defends_catch",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by a hawk.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after fighting a hawk.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["claw-wound"],
                    "scars": ["BACK", "BEAKLOWER", "BEAKSIDE", "HINDLEG", "ONE", "TWO"],
                }
            ],
            "tags": [],
            "relationships": [],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "At the edge of camp, m_c approaches a hawk feeding on its catch. The bird lashes out with its "
        "talons, leaving m_c wounded before {PRONOUN/m_c/subject} {VERB/m_c/back/backs} away.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["claw-wound"],
                "scars": ["BACK", "BEAKLOWER", "BEAKSIDE", "HINDLEG", "ONE", "TWO"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred when a hawk defended its catch with its talons.",
                "death": "m_c died from wounds received when a hawk defended its catch.",
            }
        ],
        "tags": [],
        "relationships": [],
        "supplies": [],
    },
    {
        "identifier": "gen_injury_clawwound_anymultiagestatustraitnotfighterothercat1",
        "source_hash": "38c31d34569a1c658d239e5c8105d71acfc99fe432bae51eef12d6f95bf5b28d",
        "mode": "hawk_cover",
        "source": {
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by a hawk while rescuing r_c.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after saving r_c from a hawk.",
                }
            ],
            "injury": [
                {
                    "cats": ["m_c"],
                    "injuries": ["claw-wound"],
                    "scars": ["BACK", "BEAKLOWER", "BEAKSIDE", "HINDLEG", "ONE", "TWO"],
                }
            ],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["trust", "respect"],
                    "amount": 15,
                    "log": {"cats_from": "cat_to saved cat_from from a hawk."},
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": True,
            "dies": False,
        },
        "text": "m_c warns r_c as a hawk dives into camp. m_c shields the younger cat until {PRONOUN/r_c/subject} "
        "{VERB/r_c/reach/reaches} cover, taking a wound from the bird's talons in the process.",
        "injury": [
            {
                "cats": ["m_c"],
                "injuries": ["claw-wound"],
                "scars": ["BACK", "BEAKLOWER", "BEAKSIDE", "HINDLEG", "ONE", "TWO"],
            }
        ],
        "history": [
            {
                "cats": ["m_c"],
                "scar": "m_c was scarred by a hawk's talons while shielding r_c near camp.",
                "death": "m_c died from wounds received while shielding r_c from a hawk near camp.",
            }
        ],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "mutual": False,
                "values": ["trust", "respect"],
                "amount": 15,
                "log": {
                    "cats_from": "cat_to shielded cat_from from a hawk until "
                    "{PRONOUN/cat_from/subject} reached cover."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "dst_misc_guardingpredators4",
        "source_hash": "b1d50929e1851239fd87c5e9baac95374a7f457de441f292de2798f5faeb2db0",
        "mode": "camp_warning_hawk",
        "source": {
            "history": [],
            "injury": [],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["high_lawful"],
                    "cats_to": ["m_c"],
                    "values": ["respect"],
                    "amount": 5,
                    "log": {
                        "cats_from": "cat_from appreciated that cat_to raised the alarm "
                        "about a hawk passing over the camp."
                    },
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "m_c calls a warning as a hawk passes over camp. r_c hears the call and moves beneath cover until "
        "it has gone.",
        "injury": [],
        "history": [],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["respect"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_from heard cat_to warn about a hawk passing near camp."
                },
            }
        ],
        "supplies": [],
    },
    {
        "identifier": "dst_misc_guardingpredators4",
        "source_hash": "8e27aa7006518455e72eee2e32f723909d824393a646c165a616d07efdfb46f2",
        "mode": "camp_warning_hyena",
        "source": {
            "history": [],
            "injury": [],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["high_lawful"],
                    "cats_to": ["m_c"],
                    "values": ["respect"],
                    "amount": 5,
                    "log": {
                        "cats_from": "cat_from appreciated that cat_to guarded camp when a "
                        "hyena was prowling nearby."
                    },
                }
            ],
            "new_cat_attributes": [],
            "outsider": {},
            "supplies": [],
            "paired": False,
            "dies": False,
        },
        "text": "m_c spots a brown hyena passing near camp and quietly warns r_c. The two keep their distance, and "
        "the hyena carries on without approaching.",
        "injury": [],
        "history": [],
        "tags": [],
        "relationships": [
            {
                "cats_from": ["r_c"],
                "cats_to": ["m_c"],
                "values": ["respect"],
                "amount": 5,
                "log": {
                    "cats_from": "cat_from heard cat_to warn about a hyena passing near camp."
                },
            }
        ],
        "supplies": [],
    },
]

SCENES = {(scene["identifier"], scene["source_hash"]): scene for scene in REVIEWED}

IDS = frozenset(key[0] for key in SCENES)
MARKER = "_ww_bird_incident_review"
ADULT_ROLES = (
    "warrior",
    "deputy",
    "leader",
    "medicine cat",
    "mediator",
    "elder",
    "queen",
)
WARNINGS = ("camp_warning_hawk", "camp_warning_hyena")
CAMP_MODES = (
    "kit_hawk_scramble",
    "hawk_intercept",
    "hawk_defends_catch",
    "hawk_cover",
    *WARNINGS,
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
    source = scene["source"]
    if (
        any(
            getattr(event, key, None) != source[key]
            for key in (
                "history",
                "injury",
                "tags",
                "relationships",
                "new_cat_attributes",
                "supplies",
            )
        )
        or bool(event.r_c) != source["paired"]
        or event.m_c.get("dies") is not source["dies"]
        or (event.outsider or {}) != source["outsider"]
        or any(
            getattr(event, key, None)
            for key in (
                "sub_type",
                "new_accessory",
                "new_gender",
                "other_clan",
                "future_event",
                "faith_effect",
            )
        )
        or (event.exclude_involved or [])
        != (["m_c", "r_c"] if scene["mode"] == "food" else [])
    ):
        return False
    event.text = event.text_template = scene["text"]
    event.m_c = dict(event.m_c, dies=False)
    for key in ("history", "injury", "tags", "relationships", "supplies"):
        setattr(event, key, deepcopy(scene[key]))
    if scene["mode"] == "loner_fall":
        event.r_c = deepcopy(event.m_c)
        event.r_c.update(status=list(ADULT_ROLES))
    elif scene["mode"] == "kit_hawk_rescue":
        event.r_c = dict(event.r_c, status=["-kitten", "-newborn"])
    elif scene["mode"] in WARNINGS:
        event.r_c = dict(event.m_c, status=["-kitten", "-newborn"])
    setattr(event, MARKER, digest)
    return True


def _present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
    ):
        return False
    group = current_group(cat, game.clan)
    if group is None or cat.status.is_lost(group):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def allowed(event, cat, owner, game):
    if event.event_id not in IDS:
        return True
    scene = _scene(event)
    if (
        scene is None
        or event.text_template != scene["text"]
        or event.m_c.get("dies") is not False
        or any(
            getattr(event, key, None) != scene[key]
            for key in ("history", "injury", "tags", "relationships", "supplies")
        )
        or not _present(cat, owner, game)
    ):
        return False
    mode = scene["mode"]
    if mode == "food":
        return True
    if cat.not_working():
        return False
    if mode in CAMP_MODES and not cat.in_camp:
        return False
    if mode.startswith("kit_"):
        return 2 <= cat.moons < 6
    if mode == "camp_eagle_wound":
        return cat.moons >= 2
    if mode.startswith("young_") or mode == "warning_owl":
        return 2 <= cat.moons < 12
    if mode == "loner_fall":
        return cat.moons >= 12 and rank(cat) in ADULT_ROLES
    if mode == "rescue_hawk":
        return cat.moons >= 12 and rank(cat) not in ("newborn", "kitten")
    return cat.moons >= 6


def partner_allowed(event, actor, other, owner, game):
    scene = _scene(event)
    if scene is None:
        return event.event_id not in IDS
    mode = scene["mode"]
    if mode not in (
        "warning_owl",
        "rescue_hawk",
        "loner_fall",
        "kit_hawk_rescue",
        "kit_hawk_scramble",
        "hawk_intercept",
        "hawk_cover",
        *WARNINGS,
    ):
        return True
    if (
        other is actor
        or not _present(other, owner, game)
        or other.not_working()
        or current_group(other, game.clan) != current_group(actor, game.clan)
    ):
        return False
    if mode in CAMP_MODES and not other.in_camp:
        return False
    if mode in ("hawk_intercept", "hawk_cover"):
        return 2 <= other.moons < 12
    if mode == "rescue_hawk":
        return 2 <= other.moons < 12
    if mode == "warning_owl":
        return other.moons >= 6 and rank(other) in ("apprentice", "warrior", "deputy")
    if mode in ("kit_hawk_rescue", "kit_hawk_scramble", *WARNINGS):
        return other.moons >= 6 and rank(other) not in ("newborn", "kitten")
    return other.moons >= 12 and rank(other) in ADULT_ROLES


def candidates(event, pool, actor, owner, game):
    if event.event_id not in IDS:
        return pool
    return [cat for cat in pool if partner_allowed(event, actor, cat, owner, game)]


def execute(event, owner, game, native, *args, **kwargs):
    if event.event_id not in IDS:
        return native(*args, **kwargs)
    scene = _scene(event)
    if not allowed(event, event.main_cat, owner, game) or not partner_allowed(
        event, event.main_cat, event.random_cat, owner, game
    ):
        return None
    event.types[:] = [kind for kind in event.types if kind != "birth_death"]
    category = "misc" if scene["mode"] in ("food", *WARNINGS) else "health"
    if category not in event.types:
        event.types.append(category)
    return native(*args, **kwargs)

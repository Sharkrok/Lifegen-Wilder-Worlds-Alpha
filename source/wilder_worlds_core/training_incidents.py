from copy import deepcopy


WARRIORS = ("warrior", "deputy", "leader")
EAGER = ("adventurous", "ambitious", "bold", "daring", "fierce", "troublesome")
NERVOUS = ("childish", "nervous", "careful", "insecure")


SOURCES = (
    (
        "gen_injury_bruises_anymultiagestatustrait1",
        "43d0ca957fdcd72bc09f9d3ea3998b3f7d8c016f8d99609667a80ba3905c5750",
        "bruises",
        "adult",
    ),
    (
        "gen_injury_scrapes_anymultiagestatustrait1",
        "644efc5b9371125d44264a515ea98b74e8db926bbc72569f50c7e187b007105c",
        "scrapes",
        "adult",
    ),
    (
        "gen_injury_sprain_anymultiagestatustrait1",
        "528c616801197ab6b8ad0c18847ffd9f5e24a8813cd2a181d168f6ca4777c4fd",
        "sprain",
        "adult",
    ),
    (
        "gen_injury_bruises_anyapprenticemultitrait1",
        "30a20214d386e88f5fadaa38e28bf42f5eb23e165389efa262896bb82133b4d8",
        "bruises",
        "apprentice",
    ),
    (
        "gen_injury_scrapes_anyapprenticemultitrait1",
        "7f8e7a71efbbec1582e92e5b0cb58bf086bbaaac828b92a1371aad4da727dce3",
        "scrapes",
        "apprentice",
    ),
    (
        "gen_injury_sprain_anyapprenticemultitrait1",
        "4c62e51ddd29dc89064c1c1290d9b54f0128673288d29c7e24eb0e87a7fc1fea",
        "sprain",
        "apprentice",
    ),
    (
        "gen_injury_sore_war_anyapprentice2",
        "fc78f3711f655cca5d6c0c198f48fec374a12dd8543321db8d7dbcfbadcd932b",
        "sore",
        "war",
    ),
    (
        "gen_injury_bruises_war_anyapprentice1",
        "5b9047e4eff5878405f2e9b0fb42b61c509f9a2acffa74a63f947ebad5ad8d28",
        "bruises",
        "war",
    ),
    (
        "dst_injury_sore_war1",
        "cb1b9fc8489405505d007684e09fc96b33e91caefb27d9a28c2fbaf8974e9dcd",
        "sore",
        "desert_war",
    ),
    (
        "dst_injury_scrapes_anyapprenticemultitrait1",
        "d9698ca82632271fdcba155c0275d7f8b64bcf5dee8b1ef089a3fa3250dad557",
        "scrapes",
        "nervous",
    ),
)

TEXTS = {
    "bruises": (
        "During sparring with r_c, m_c misjudges a turn and lands hard on "
        "{PRONOUN/m_c/poss} shoulder. r_c ends the bout, and m_c returns to "
        "camp with a tender bruise."
    ),
    "scrapes": (
        "During sparring with r_c, m_c skids over rough ground, scraping "
        "{PRONOUN/m_c/poss} side. The pair stops to check the scrapes before "
        "heading back to camp."
    ),
    "sprain": (
        "During sparring with r_c, m_c lands awkwardly and twists a front paw. "
        "r_c stops the bout and stays beside m_c for the careful walk back to camp."
    ),
    "sore": (
        "After a long battle lesson with r_c, m_c returns to camp with aching "
        "muscles. The pair calls an end to practice so m_c can rest."
    ),
    "nervous": (
        "During battle practice with r_c, m_c hesitates, misplaces a paw and "
        "skids across the rough ground. r_c stops to check the painful scrapes, "
        "then accompanies m_c back to camp."
    ),
    "desert_war": (
        "After a long battle lesson with r_c across the uneven desert "
        "ground, m_c returns to camp with aching muscles. The pair ends "
        "practice so m_c can rest."
    ),
    "war_bruises": (
        "During a wartime sparring session with r_c, m_c takes an awkward "
        "tumble and bruises {PRONOUN/m_c/poss} shoulder. r_c calls a halt; "
        "m_c worries about facing o_c_n while sore."
    ),
}


def scenes():
    reviewed = []
    for identifier, digest, condition, context in SOURCES:
        war = context in ("war", "desert_war")
        roles = ["apprentice", *WARRIORS] if context == "adult" else ["apprentice"]
        traits = [] if war else list(NERVOUS if context == "nervous" else EAGER)
        actor = dict(
            age=["any"],
            status=roles,
            relationship_status=[],
            skill=[],
            not_skill=[],
            trait=traits,
            not_trait=[],
            backstory=[],
            dies=False,
            gender=[],
        )
        injury = [dict(cats=["m_c"], injuries=[condition])]
        caption = (
            "war_bruises"
            if war and condition == "bruises"
            else context
            if context in ("nervous", "desert_war")
            else condition
        )
        history = (
            [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred by scrapes sustained during practice with r_c.",
                    death="m_c died from complications of scrapes sustained during practice with r_c.",
                )
            ]
            if condition == "scrapes"
            else []
        )
        row = dict(
            identifier=identifier,
            source_hash=digest,
            mode="training",
            source=dict(history=[], injury=deepcopy(injury), tags=[], relationships=[]),
            source_m_c=actor,
            source_r_c={},
            source_season=["any"],
            source_optional=dict(
                location=["desert"]
                if context in ("desert_war", "nervous")
                else ["any"],
                sub_type=["war"] if war else [],
            ),
            text=TEXTS[caption],
            injury=injury,
            history=history,
            relationships=[
                dict(
                    cats_from=["m_c"],
                    cats_to=["r_c"],
                    values=["trust", "comfort"],
                    amount=2,
                    mutual=False,
                    log=dict(
                        cats_from="cat_to stopped practice and helped cat_from rest after an injury."
                    ),
                )
            ],
            training=True,
            actor_roles=roles,
            minimum_moons=6,
            activity_kinds=["training"],
            onset_conditions=[condition],
            suppress_additional=True,
        )
        if condition != "sore":
            row["activity_focuses"] = ["Sparring", "Brawling"]
        if war:
            row["war_training"] = True
        if context in ("desert_war", "nervous"):
            row["exposure"] = "desert"
        reviewed.append(row)
    return reviewed

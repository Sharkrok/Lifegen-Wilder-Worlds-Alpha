from copy import deepcopy

from .camp_incidents import ADULTS, OLDER, actor


SOURCES = (
    (
        "multi_injury_anysprain2",
        "9734911c8ac9f7fe4a0f5d01a33a37aceccfc65732e3fac02cbe9014d9040f0d",
        "rut",
    ),
    (
        "multi_injury_anysmallcut1",
        "ab3f78d93d4e5a75e57490abf4c8c8004a061a53682490050c795939664d43c9",
        "branch_cut",
    ),
    (
        "multi_injury_anybruisestree1",
        "585919d284d0dfdc746f15499e55466fb5c75b4c165afbeb8fb9e7b454797bb8",
        "branch_bruise",
    ),
    (
        "multi_injury_anybruisesshowoff1",
        "2e7c282f2bfcc64d2f7bd6c9f963f9cf046e0ddfefcdea5966be100aef35103d",
        "climbing_lesson",
    ),
    (
        "gen_injury_cliffbreak1",
        "915ebd7a055a82eb2b096d2809f64522880df3a6c69eccc96f21db1455f45918",
        "slope",
    ),
    (
        "gen_injury_smallcut_any2",
        "43c6ca83387952ea5b62885688308914fcb78f055924c7c477ddc4138485bac4",
        "branch_work",
    ),
    (
        "gen_injury_bruises_anymultiagestatustraitfighter2",
        "df6a51206fb11cb5de5edba4137e55ca8fe1e9f915bd31c4215ef5412b853b1e",
        "fox",
    ),
    (
        "gen_injury_bruises_anymultiagestatustraitfighter3",
        "bf44476ca5017c9e82787765250088d7a6c45dbc6f6ab62bcea88f17782ca851",
        "dog",
    ),
)
TEXTS = {
    "rut": (
        "Walking with r_c, m_c catches a paw in a shallow rut and twists it. "
        "r_c slows down and stays beside {PRONOUN/m_c/object} for the careful return to camp."
    ),
    "branch_cut": (
        "Climbing over a fallen branch beside camp, m_c catches a paw on a splinter. "
        "r_c helps {PRONOUN/m_c/object} step down and checks the small cut."
    ),
    "branch_bruise": (
        "m_c loses footing while clambering over a fallen branch beside camp and "
        "bumps {PRONOUN/m_c/poss} side on the ground. r_c helps {PRONOUN/m_c/object} up and checks the bruise."
    ),
    "climbing_lesson": (
        "Practicing {PRONOUN/m_c/poss} footing with r_c, m_c climbs onto a low bough "
        "to show off. It gives way, and m_c lands heavily on a foreleg. r_c ends the lesson "
        "and stays beside {PRONOUN/m_c/object} for the slow return to treatment."
    ),
    "slope": (
        "Walking with r_c, m_c slips down a short rocky slope and lands heavily on a "
        "foreleg. Keeping weight off the limb, m_c makes a slow return to camp with r_c nearby."
    ),
    "branch_work": (
        "Helping r_c move fallen branches out of a path in camp, m_c catches a paw "
        "on a splinter. The pair stops work to have the small cut checked."
    ),
    "fox": (
        "A fox comes close while m_c and r_c are outside camp. The pair backs away, "
        "but m_c slips while turning and bumps {PRONOUN/m_c/poss} side against the ground. "
        "They return to camp with m_c nursing a bruise."
    ),
    "dog": (
        "A dog rushes toward m_c and r_c outside camp. The two hurry into narrow cover; "
        "m_c knocks {PRONOUN/m_c/poss} side against a root on the way in. They wait for the dog "
        "to move on before returning to camp to have the bruise checked."
    ),
}
FIGHTERS = (
    "adventurous",
    "ambitious",
    "bloodthirsty",
    "bold",
    "daring",
    "fierce",
    "vengeful",
)


def scenes():
    result = []
    for identifier, digest, kind in SOURCES:
        old_actor = actor()
        locations = ["any"]
        conditions = ["bruises"]
        history = []
        old_relationships = []
        if kind == "rut":
            locations = ["plains", "forest"]
            conditions = ["sprain"]
        elif kind.startswith("branch_") and kind != "branch_work":
            locations = ["beach", "mountainous", "forest", "wetlands"]
            conditions = ["small cut"] if kind == "branch_cut" else ["bruises"]
        elif kind == "climbing_lesson":
            locations = ["beach", "forest", "mountainous", "wetlands"]
            conditions = ["broken bone"]
            old_actor = actor(
                ("apprentice",),
                age=("adolescent",),
                traits=(
                    "adventurous",
                    "ambitious",
                    "bold",
                    "childish",
                    "confident",
                    "daring",
                    "playful",
                    "troublesome",
                ),
            )
            history = [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred after falling from a tall tree.",
                    death="m_c died from {PRONOUN/m_c/poss} wounds after falling from a tall tree.",
                )
            ]
        elif kind == "slope":
            locations = ["mountainous", "beach", "forest"]
            conditions = ["broken bone"]
            old_actor = actor(age=("-kitten",))
            history = [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred when {PRONOUN/m_c/subject} fell off a cliff.",
                    death="m_c died from {PRONOUN/m_c/poss} wounds after falling off a cliff.",
                )
            ]
        elif kind == "branch_work":
            conditions = ["small cut"]
            old_actor = actor(age=("senior", *OLDER[:-1]))
        elif kind in ("fox", "dog"):
            old_actor = actor(
                ("apprentice", "warrior", "deputy", "leader"),
                traits=FIGHTERS,
                skill=["FIGHTER,3" if kind == "fox" else "FIGHTER,2"],
            )
            old_relationships = [
                dict(
                    cats_from=["clan", "high_aggress"],
                    cats_to=["m_c"],
                    mutual=True,
                    values=["respect"],
                    amount=15 if kind == "fox" else 10,
                    log=dict(
                        cats_from="cat_from was impressed by how cat_to came out of a fight with a "
                        + kind
                        + " with only a few bruises."
                    ),
                )
            ]
        injury = [dict(cats=["m_c"], injuries=conditions)]
        new_history = []
        if history:
            mechanism = (
                "a heavy landing on a foreleg after a low branch broke during a lesson"
                if kind == "climbing_lesson"
                else "a heavy landing on a foreleg after slipping down a short rocky slope"
            )
            new_history = [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred by " + mechanism + ".",
                    death="m_c died from injuries caused by " + mechanism + ".",
                )
            ]
        row = dict(
            identifier=identifier,
            source_hash=digest,
            mode="physical_incident",
            physical_kind=kind,
            exposure="habitat",
            source_m_c=old_actor,
            source_r_c={},
            source_season=["any"],
            source_optional=dict(location=locations, sub_type=[]),
            source=dict(
                history=history,
                injury=deepcopy(injury),
                tags=[],
                relationships=old_relationships,
            ),
            text=TEXTS[kind],
            injury=injury,
            history=new_history,
            relationships=[
                dict(
                    cats_from=["m_c"],
                    cats_to=["r_c"],
                    values=["trust", "comfort"],
                    amount=2,
                    mutual=True,
                    log=dict(
                        cats_from="cat_from and cat_to stayed together and returned for care after an accident."
                    ),
                )
            ],
            onset_conditions=conditions,
            suppress_additional=True,
        )
        if kind in ("branch_cut", "branch_bruise", "branch_work"):
            row.update(
                camp=True,
                camp_helper="workmate" if kind == "branch_work" else "adult",
                independent_helper=True,
                helper_roles=list(ADULTS),
                helper_minimum_moons=12,
                minimum_moons=6 if kind == "branch_work" else 2,
            )
            if kind == "branch_work":
                row["camp_work"] = True
            else:
                row["supervised_climb"] = True
        else:
            row["activity_kinds"] = ["hunting", "border", "training"]
        if kind == "climbing_lesson":
            row.update(
                activity_kinds=["training"],
                activity_focuses=["Footwork"],
                training=True,
                actor_roles=["apprentice"],
            )
        result.append(row)
    return result


def environment(scene, actor, game, outing):

    from .ground_conditions import evidence
    from .wildlife_habitats import profile

    value = evidence("habitat", actor, game, outing)
    if value is None:
        return None
    ground = value["conditions"]
    locations = scene["source_optional"]["location"]
    if "any" not in locations and ground["biome"] not in locations:
        return None
    local = profile(ground["biome"], ground["camp"])
    if local is None:
        return None
    kind = scene["physical_kind"]
    if kind == "climbing_lesson" and local["theme"] not in ("forest", "wetland"):
        return None
    if kind == "fox" and "fox" not in local["predators"]:
        return None
    if kind in ("dog", "dog_rescue") and not any(
        animal == "dog" or animal.endswith(" dog") for animal in local["predators"]
    ):
        return None
    value.update(habitat=local["theme"], physical_kind=kind)
    return value


def fatal_scenes():

    return [
        {
            "identifier": "gen_death_murder_anylead4",
            "source_hash": "efcae6b0a16830e49b9aceeddfc9acdde089860024cc06cb35083605178ec21a",
            "mode": "physical_incident",
            "physical_kind": "dog",
            "exposure": "habitat",
            "fatal": True,
            "preserve_partner": True,
            "category": "birth_death",
            "source_m_c": {
                "status": ["leader", "deputy", "warrior"],
                "skill": ["-FIGHTER,3"],
                "dies": True,
                "age": ["any"],
                "relationship_status": [],
                "not_skill": [],
                "trait": [],
                "not_trait": [],
                "backstory": [],
                "gender": [],
            },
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
            "source_season": ["any"],
            "source_optional": {
                "location": ["any"],
                "sub_type": ["murder"],
                "future_event": [
                    {
                        "event_type": "misc",
                        "pool": {"sub_type": ["murder_reveal"]},
                        "moon_delay": [1, 12],
                        "involved_cats": {
                            "m_c": "r_c",
                            "mur_c": "m_c",
                            "r_c": {"age": ["any"]},
                        },
                    }
                ],
            },
            "source": {
                "history": [
                    {
                        "cats": ["m_c"],
                        "death": "m_c was indirectly murdered by r_c in a fatal dog attack.",
                    }
                ],
                "injury": [],
                "tags": ["all_lives"],
                "relationships": [],
            },
            "text": "A pack of dogs cuts off m_c and r_c during their outing. r_c escapes through cover, "
            "leaving m_c trapped and unable to fend off the dogs alone.",
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was indirectly murdered by r_c in a fatal dog attack.",
                }
            ],
            "injury": [],
            "relationships": [],
            "activity_kinds": ["hunting", "border", "training", "med"],
            "actor_roles": ["leader", "deputy", "warrior"],
        }
    ]

from copy import deepcopy

from .camp_incidents import ADULTS, OLDER, actor


APPRENTICES = (
    "apprentice",
    "medicine cat apprentice",
    "mediator apprentice",
    "queen's apprentice",
)
SOURCES = (
    (
        "gen_injury_bitewound_anymultitraitmultiage1",
        "f5dabea8f81e9f9a86f4152e62c726ab563528f678c8680016cf53f0c5366945",
        "dog_rescue",
    ),
    (
        "gen_injury_clawwound_anymultitraitmultiage2",
        "b391245d5f46c5b5bc407bb1eebc7cf894d0f640a677aac2e31cf75fc079ea4e",
        "rogue_rescue",
    ),
    (
        "gen_injury_bruises_anymultiagestatustraitfighter1",
        "6e5a22b3ab1b8ec1c5f50ede3e5f5390bc8452d13a9219692e8c680cca1ec0e4",
        "rogue_warning",
    ),
)
TEXTS = {
    "dog_rescue": (
        "Outside camp with m_c, r_c is cut off by a dog. m_c distracts it long enough "
        "for r_c to slip through a narrow gap, but its snapping jaws catch {PRONOUN/m_c/poss} "
        "foreleg before {PRONOUN/m_c/subject} can follow. The pair retreats together and returns for treatment."
    ),
    "rogue_rescue": (
        "m_c and r_c startle n_c:0 while passing a resting place beside the path. "
        "n_c:0 lashes out as r_c backs away. m_c steps between them and takes a swipe to the foreleg "
        "while helping r_c retreat. The pair gives n_c:0 space and returns to camp for treatment."
    ),
    "rogue_warning": (
        "On a path with r_c, m_c comes face to face with n_c:0. Both startle, "
        "and n_c:0 hisses a warning. Scrambling backward, m_c bumps {PRONOUN/m_c/poss} side "
        "against a root. The two Clanmates leave n_c:0 in peace and head back to have the bruise checked."
    ),
}
HELPFUL = (
    "calm",
    "compassionate",
    "thoughtful",
    "daring",
    "bold",
    "fierce",
    "bloodthirsty",
    "vengeful",
)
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
        rescue = kind != "rogue_warning"
        animal = "dog" if kind == "dog_rescue" else "rogue"
        condition = (
            "bite-wound" if animal == "dog" else "claw-wound" if rescue else "bruises"
        )
        old_actor = (
            actor(age=OLDER, traits=HELPFUL)
            if rescue
            else actor(
                ("apprentice", "warrior", "deputy", "leader"),
                traits=FIGHTERS,
                skill=["FIGHTER,2"],
            )
        )
        old_partner = actor(age=OLDER) if rescue else {}
        injury = [dict(cats=["m_c"], injuries=[condition])]
        old_history = (
            [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred while trying to save r_c from a "
                    + animal
                    + ".",
                    death="m_c died from {PRONOUN/m_c/poss} wounds after trying to save r_c from a "
                    + animal
                    + ".",
                )
            ]
            if rescue
            else []
        )
        old_relationships = []
        if rescue:
            old_relationships.append(
                dict(
                    cats_from=["r_c"],
                    cats_to=["m_c"],
                    mutual=False,
                    values=["respect", "trust"],
                    amount=25,
                    log=dict(
                        cats_from="cat_to leaped to cat_from's defense when {PRONOUN/cat_to/subject} saw a "
                        + animal
                        + " attacking {PRONOUN/cat_from/object}."
                    ),
                )
            )
        if kind == "rogue_rescue":
            old_relationships.append(
                dict(
                    cats_from=["n_c:0"],
                    cats_to=["m_c", "r_c"],
                    mutual=True,
                    values=["like"],
                    amount=-10,
                    log=dict(cats_from="n_c:0 attacked r_c but was fought off by m_c."),
                )
            )
        elif kind == "rogue_warning":
            old_relationships.extend(
                [
                    dict(
                        cats_from=["n_c:0"],
                        cats_to=["m_c"],
                        mutual=True,
                        values=["like"],
                        amount=-10,
                        log=dict(cats_from="cat_from and cat_to got into a fight."),
                    ),
                    dict(
                        cats_from=["clan", "high_aggress"],
                        cats_to=["m_c"],
                        mutual=True,
                        values=["respect"],
                        amount=10,
                        log=dict(
                            cats_from="cat_from was impressed by how cat_to came out of a fight with a rogue with only a few bruises."
                        ),
                    ),
                ]
            )
        new_relationships = deepcopy(old_relationships[:1])
        if rescue:
            new_relationships[0]["log"]["cats_from"] = (
                "cat_to helped cat_from escape and was wounded during their retreat."
            )
        else:
            new_relationships[0]["log"]["cats_from"] = (
                "cat_from and cat_to startled each other during an uneasy encounter."
            )
            new_relationships.append(
                dict(
                    cats_from=["m_c"],
                    cats_to=["r_c"],
                    mutual=True,
                    values=["trust", "comfort"],
                    amount=2,
                    log=dict(
                        cats_from="cat_from and cat_to stayed together and returned for care after a tense encounter."
                    ),
                )
            )
        if kind == "rogue_rescue":
            new_relationships.append(
                dict(
                    cats_from=["n_c:0"],
                    cats_to=["m_c", "r_c"],
                    mutual=True,
                    values=["like"],
                    amount=-10,
                    log=dict(
                        cats_from="n_c:0 lashed out when surprised, and m_c helped r_c retreat."
                    ),
                )
            )
        new_history = []
        if rescue:
            opponent = "a dog" if animal == "dog" else "n_c:0"
            new_history = [
                dict(
                    cats=["m_c"],
                    scar="m_c was scarred while helping r_c retreat from "
                    + opponent
                    + ".",
                    death="m_c died from wounds received while helping r_c retreat from "
                    + opponent
                    + ".",
                )
            ]
        optional = dict(location=["any"], sub_type=[])
        if animal == "rogue":
            optional["new_cat_attributes"] = [
                ["meeting", "rogue"] + ([] if rescue else ["exists"])
            ]
        result.append(
            dict(
                identifier=identifier,
                source_hash=digest,
                mode="paired_encounter",
                physical_kind=kind,
                exposure="habitat",
                apprentice_companion=True,
                source_m_c=old_actor,
                source_r_c=old_partner,
                source_season=["any"],
                source_optional=optional,
                source=dict(
                    history=old_history,
                    injury=deepcopy(injury),
                    tags=[],
                    relationships=old_relationships,
                ),
                text=TEXTS[kind],
                injury=injury,
                history=new_history,
                relationships=new_relationships,
                activity_kinds=["hunting", "border", "training", "med"],
                onset_conditions=[condition],
                suppress_additional=True,
            )
        )
    return result
